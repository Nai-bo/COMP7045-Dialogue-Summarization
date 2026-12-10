"""Summarization backends used by the local web demo.

TextRank is intentionally dependency-free so the application can run on a
CPU without downloading a model. BART is optional and loads lazily only when
the caller selects the bart mode and a model identifier is configured.
"""

from __future__ import annotations

import math
import os
import re
import threading
from dataclasses import dataclass
from typing import Optional


_SPEAKER_RE = re.compile(r"^\s*[A-Za-z][A-Za-z0-9 ._'\-]{0,40}:\s*")
_WORD_RE = re.compile(r"[A-Za-z0-9']+")

_STOPWORDS = {
    "a",
    "about",
    "after",
    "again",
    "all",
    "also",
    "am",
    "an",
    "and",
    "any",
    "are",
    "as",
    "at",
    "be",
    "because",
    "been",
    "before",
    "but",
    "by",
    "can",
    "could",
    "did",
    "do",
    "does",
    "for",
    "from",
    "had",
    "has",
    "have",
    "he",
    "her",
    "here",
    "him",
    "his",
    "how",
    "i",
    "if",
    "in",
    "is",
    "it",
    "its",
    "just",
    "me",
    "more",
    "my",
    "no",
    "not",
    "of",
    "on",
    "or",
    "our",
    "out",
    "she",
    "so",
    "some",
    "that",
    "the",
    "their",
    "them",
    "then",
    "there",
    "they",
    "this",
    "to",
    "up",
    "us",
    "was",
    "we",
    "were",
    "what",
    "when",
    "where",
    "which",
    "who",
    "will",
    "with",
    "would",
    "you",
    "your",
}


@dataclass(frozen=True)
class RougeResult:
    rouge1: float
    rouge2: float
    rouge_l: float


def _split_sentences(text: str) -> list[str]:
    """Split dialogue lines and punctuation into compact candidate sentences."""
    lines = [line.strip() for line in text.splitlines() if line.strip()]
    sentences: list[str] = []

    for line in lines:
        parts = re.split(r"(?<=[.!?])\s+", line)
        sentences.extend(part.strip() for part in parts if part.strip())

    return sentences


def _content_tokens(sentence: str) -> set[str]:
    without_speaker = _SPEAKER_RE.sub("", sentence)
    words = [word.lower() for word in _WORD_RE.findall(without_speaker)]
    content = {word for word in words if word not in _STOPWORDS and len(word) > 1}
    return content or set(words)


def _similarity(left: set[str], right: set[str]) -> float:
    if not left or not right:
        return 0.0
    return len(left & right) / math.sqrt(len(left) * len(right))


class TextRankSummarizer:
    """Small extractive baseline with a PageRank-style sentence graph."""

    def summarize(self, text: str, num_sentences: int = 3) -> str:
        sentences = _split_sentences(text)
        if not sentences:
            raise ValueError("Dialogue is empty.")
        if len(sentences) == 1:
            return sentences[0]

        count = max(1, min(num_sentences, len(sentences)))
        tokens = [_content_tokens(sentence) for sentence in sentences]
        size = len(sentences)
        matrix = [[0.0] * size for _ in range(size)]

        for i in range(size):
            for j in range(i + 1, size):
                value = _similarity(tokens[i], tokens[j])
                matrix[i][j] = value
                matrix[j][i] = value

        damping = 0.85
        scores = [1.0 / size] * size
        for _ in range(40):
            next_scores = [(1.0 - damping) / size] * size
            for i in range(size):
                total = sum(matrix[i])
                if total == 0:
                    continue
                for j in range(size):
                    if matrix[i][j]:
                        next_scores[j] += damping * scores[i] * matrix[i][j] / total
            if max(abs(a - b) for a, b in zip(scores, next_scores)) < 1e-6:
                scores = next_scores
                break
            scores = next_scores

        ranked = sorted(
            range(size),
            key=lambda index: (scores[index], len(tokens[index])),
            reverse=True,
        )
        selected = sorted(ranked[:count])
        return " ".join(sentences[index] for index in selected)


def calculate_rouge(prediction: str, reference: str) -> Optional[RougeResult]:
    """Return ROUGE F1 values when the optional scorer is installed."""
    try:
        from rouge_score import rouge_scorer
    except ImportError:
        return None

    scorer = rouge_scorer.RougeScorer(
        ["rouge1", "rouge2", "rougeL"],
        use_stemmer=True,
    )
    scores = scorer.score(reference, prediction)
    return RougeResult(
        rouge1=round(scores["rouge1"].fmeasure * 100, 2),
        rouge2=round(scores["rouge2"].fmeasure * 100, 2),
        rouge_l=round(scores["rougeL"].fmeasure * 100, 2),
    )


class BartSummarizer:
    """Optional lazy BART backend.

    Set BART_MODEL_ID to a local fine-tuned model directory or a Hugging Face
    checkpoint. The model is never downloaded until the first BART request.
    """

    def __init__(self, model_id: str, max_input_length: int = 512) -> None:
        self.model_id = model_id.strip()
        self.max_input_length = max_input_length
        self._backend = None
        self._lock = threading.Lock()

    @property
    def configured(self) -> bool:
        return bool(self.model_id)

    def _load_backend(self):
        if self._backend is not None:
            return self._backend
        if not self.configured:
            raise RuntimeError(
                "BART is not configured. Set BART_MODEL_ID to a local model "
                "directory or a Hugging Face checkpoint."
            )

        import torch
        from transformers import AutoModelForSeq2SeqLM, AutoTokenizer

        device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
        tokenizer = AutoTokenizer.from_pretrained(self.model_id)
        model = AutoModelForSeq2SeqLM.from_pretrained(self.model_id).to(device).eval()
        self._backend = tokenizer, model
        return self._backend

    def summarize(self, text: str) -> tuple[str, bool]:
        import torch

        with self._lock:
            tokenizer, model = self._load_backend()
            num_tokens = len(tokenizer(text, truncation=False, verbose=False)["input_ids"])
            inputs = tokenizer(
                text,
                truncation=True,
                max_length=self.max_input_length,
                return_tensors="pt",
            ).to(model.device)
            with torch.inference_mode():
                output = model.generate(
                    **inputs,
                    generation_config=model.generation_config,
                    use_model_defaults=False,
                    max_length=128,
                    min_length=16,
                    num_beams=2,
                    length_penalty=2.0,
                    no_repeat_ngram_size=3,
                    early_stopping=True,
                    do_sample=False,
                    use_cache=True,
                )
            summary = tokenizer.decode(output[0], skip_special_tokens=True).strip()
            if not summary:
                raise RuntimeError("BART returned no summary.")
            return summary, num_tokens > self.max_input_length


def bart_model_id_from_environment() -> str:
    return os.getenv("BART_MODEL_ID", "").strip()
