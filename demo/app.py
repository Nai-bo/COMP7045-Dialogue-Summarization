from __future__ import annotations

import logging
import os
from pathlib import Path
from time import perf_counter

import gradio as gr
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from schemas import (
    HealthResponse,
    RougeResponse,
    SummarizeRequest,
    SummarizeResponse,
)
from summarizer import (
    BartSummarizer,
    TextRankSummarizer,
    bart_model_id_from_environment,
    calculate_rouge,
)


logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("samsum-webapp")

BASE_DIR = Path(__file__).resolve().parent
STATIC_DIR = BASE_DIR / "static"

app = FastAPI(
    title="SAMSum 对话摘要 API",
    description="对英文多人对话生成摘要，支持 BART、TextRank 和可选的 ROUGE 评分。",
    version="0.1.0",
)

# The demo is intentionally open. Add authentication before public deployment
# if the endpoint will receive sensitive conversations.
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

textrank = TextRankSummarizer()
bart = BartSummarizer(
    bart_model_id_from_environment(),
    max_input_length=int(os.getenv("BART_MAX_INPUT_LENGTH", "512")),
)


@app.get('/demo', include_in_schema=False)
@app.get('/demo/', include_in_schema=False)
@app.get("/", include_in_schema=False)
def index() -> FileResponse:
    return FileResponse(STATIC_DIR / "index.html")


@app.get("/api/health", response_model=HealthResponse, summary="查询服务状态")
def health() -> HealthResponse:
    return HealthResponse(
        status="ok",
        textrank_ready=True,
        bart_configured=bart.configured,
        bart_model=bart.model_id or None,
        max_characters=20_000,
    )


@app.post("/api/summarize", response_model=SummarizeResponse, summary="生成对话摘要")
def summarize(payload: SummarizeRequest) -> SummarizeResponse:
    text = payload.text.strip()
    if not text:
        raise HTTPException(status_code=400, detail="对话不能为空。")

    started = perf_counter()
    requested_mode = payload.mode
    effective_mode = "textrank"
    model_name = "TextRank"
    truncated = False
    fallback_used = False
    warning = None

    if requested_mode == "bart":
        if not bart.configured:
            fallback_used = True
            warning = (
                "BART 尚未配置，已使用 TextRank。设置 BART_MODEL_ID 后即可启用模型摘要。"
            )
            summary = textrank.summarize(text, payload.num_sentences)
        else:
            try:
                summary, truncated = bart.summarize(text)
                effective_mode = "bart"
                model_name = bart.model_id
            except Exception:
                logger.exception("BART inference failed; falling back to TextRank.")
                fallback_used = True
                warning = "BART 推理失败，已降级为 TextRank。请查看服务日志。"
                summary = textrank.summarize(text, payload.num_sentences)
    else:
        summary = textrank.summarize(text, payload.num_sentences)

    rouge = None
    reference = payload.reference.strip() if payload.reference else ""
    if reference:
        score = calculate_rouge(summary, reference)
        if score is not None:
            rouge = RougeResponse(
                rouge1=score.rouge1,
                rouge2=score.rouge2,
                rouge_l=score.rouge_l,
            )

    return SummarizeResponse(
        summary=summary,
        requested_mode=requested_mode,
        effective_mode=effective_mode,
        model_name=model_name,
        latency_ms=round((perf_counter() - started) * 1000, 1),
        truncated=truncated,
        fallback_used=fallback_used,
        warning=warning,
        rouge=rouge,
    )


app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")


def demo_summary(dialogue: str) -> tuple[str, str]:
    if not dialogue.strip() or len(dialogue) > 20_000:
        raise gr.Error("请输入 1 至 20,000 字符的对话。")
    result = summarize(SummarizeRequest(text=dialogue, mode="bart"))
    notes = [f"{result.effective_mode.upper()} · {result.latency_ms:.0f} ms"]
    if result.truncated:
        notes.append("输入已截断")
    if result.warning:
        notes.append(result.warning)
    return result.summary, " | ".join(notes)


demo = gr.Interface(
    fn=demo_summary,
    inputs=gr.Textbox(label="英文对话", lines=8, placeholder="Amanda: I baked cookies.\nJerry: Great!"),
    outputs=[gr.Textbox(label="摘要", lines=3), gr.Textbox(label="模型与耗时")],
    title="BART 对话摘要",
    api_name="summarize_dialogue",
    flagging_mode="never",
    analytics_enabled=False,
)
app = gr.mount_gradio_app(app, demo, path="/gradio")
