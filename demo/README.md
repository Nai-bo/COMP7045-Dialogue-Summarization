# SAMSum 对话摘要工作台

在网页里粘贴英文多人对话，或点击 **载入示例**。选择 BART 或 TextRank 后点击 **生成摘要**。结果区显示摘要、实际推理模型和耗时。若有参考摘要，展开 **评估选项** 并在生成前填入，即可查看 ROUGE 分数。

## 本机启动

在仓库根目录进入演示目录，用 Python 3.12 创建虚拟环境。

```bash
cd demo
python -m venv .venv
```

Windows PowerShell 中运行 `.\.venv\Scripts\Activate.ps1` 激活虚拟环境。macOS 或 Linux 中运行 `source .venv/bin/activate`。然后安装依赖并启动服务。

```bash
python -m pip install -r requirements.txt
python -m uvicorn app:app --host 127.0.0.1 --port 8000
```

| 本机地址 | 功能 |
|---|---|
| [localhost:8000/demo/](http://127.0.0.1:8000/demo/) | 对话摘要工作台 |
| [localhost:8000/gradio/](http://127.0.0.1:8000/gradio/) | Gradio 演示 |
| [localhost:8000/docs](http://127.0.0.1:8000/docs) | FastAPI 接口文档与在线调试 |

## 启用 BART

安装依赖后即可在 CPU 上运行 TextRank。使用 BART 时，先安装 PyTorch 2.6 或更高版本，再在启动服务前设置 `BART_MODEL_ID`。可以指定本地 Hugging Face 权重目录，也可以用[第三方公开 SAMSum BART 权重](https://huggingface.co/philschmid/bart-large-cnn-samsum)体验。

```powershell
python -m pip install "torch>=2.6"
$env:BART_MODEL_ID = "philschmid/bart-large-cnn-samsum"
python -m uvicorn app:app --host 127.0.0.1 --port 8000
```

macOS 或 Linux 用户可通过 `export BART_MODEL_ID=philschmid/bart-large-cnn-samsum` 设置同一变量。复现原实验后，也可将模型路径设为 Notebook 生成的 `bart-samsum-final` 绝对路径。

首次请求 BART 时会加载模型。使用远程模型 ID 时，还可能下载权重。工作台默认最多输入 512 token，使用 beam size 2。BART 加载或生成失败时，页面会显示 TextRank 摘要并标明降级。

仓库首页的实测截图来自本机 SAMSum 试跑权重，实验结果表来自原 Notebook。

## 使用 Docker

在 `demo/` 目录构建镜像并启动服务。以下命令默认启动 TextRank。

```bash
docker build -t dialogue-brief .
docker run --rm -p 127.0.0.1:8000:8000 dialogue-brief
```

使用公开 BART 权重时，在镜像名之前添加 `-e BART_MODEL_ID=philschmid/bart-large-cnn-samsum`。使用本地权重时，将模型目录以只读方式挂载到 `/models/bart`，并设置 `BART_MODEL_ID=/models/bart`。下面是 PowerShell 示例，按实际位置修改权重路径。

```powershell
$model = (Resolve-Path 'C:/models/bart-samsum-final').Path
docker run --rm -p 127.0.0.1:8000:8000 --mount "type=bind,source=$model,target=/models/bart,readonly" -e BART_MODEL_ID=/models/bart dialogue-brief
```

## API 与代码

在接口文档中打开 `POST /api/summarize`，点击 **Try it out**，填入如下请求并执行。

```json
{
  "text": "Amanda: I baked cookies.\nJerry: Can you bring some tomorrow?\nAmanda: Yes.",
  "mode": "textrank",
  "num_sentences": 2,
  "reference": "Amanda will bring cookies tomorrow."
}
```

响应包含摘要 `summary`、实际模型 `effective_mode`、耗时 `latency_ms`、是否降级 `fallback_used`、是否截断 `truncated`，以及填写参考摘要后计算的 `rouge`。接口最多接收 20,000 个字符，BART 仍按模型的 token 长度限制截断。

- `app.py` 提供 FastAPI 路由和 Gradio 演示，并选择推理方式。
- `summarizer.py` 实现 TextRank、按需加载的 BART 推理和 ROUGE 评分。
- `schemas.py` 定义请求和响应字段。
- `static/` 存放工作台页面，结果由 FastAPI 接口返回。

在 `demo/` 目录运行 `python -m pytest -q tests` 检查接口与摘要功能。
