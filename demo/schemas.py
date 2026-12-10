from typing import Literal, Optional

from pydantic import BaseModel, Field


SummaryMode = Literal["textrank", "bart"]


class SummarizeRequest(BaseModel):
    text: str = Field(min_length=1, max_length=20_000)
    mode: SummaryMode = "textrank"
    num_sentences: int = Field(default=3, ge=1, le=6)
    reference: Optional[str] = Field(default=None, max_length=5_000)


class RougeResponse(BaseModel):
    rouge1: float
    rouge2: float
    rouge_l: float


class SummarizeResponse(BaseModel):
    summary: str
    requested_mode: SummaryMode
    effective_mode: str
    model_name: str
    latency_ms: float
    truncated: bool
    fallback_used: bool
    warning: Optional[str] = None
    rouge: Optional[RougeResponse] = None


class HealthResponse(BaseModel):
    status: str
    textrank_ready: bool
    bart_configured: bool
    bart_model: Optional[str] = None
    max_characters: int
