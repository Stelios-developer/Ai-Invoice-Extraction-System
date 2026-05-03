"""AI assistant schemas."""
from __future__ import annotations

from typing import List, Literal, Optional

from pydantic import BaseModel, Field


class AISource(BaseModel):
    invoice_id: int
    invoice_number: str


class AIAnswerResponse(BaseModel):
    question: str
    answer: str
    mode: Literal["rule_based", "llm"]
    confidence: float = Field(..., ge=0.0, le=1.0)
    sources: List[AISource] = Field(default_factory=list)


class AIQuestionRequest(BaseModel):
    question: str = Field(..., min_length=1, max_length=1000)


class InvoiceSummaryResponse(BaseModel):
    invoice_id: int
    summary: str
    mode: Literal["rule_based", "llm"]
    confidence: Optional[float] = None
