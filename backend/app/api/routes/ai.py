"""AI assistant endpoints."""
from __future__ import annotations

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.api.deps import get_db
from app.schemas.ai import (
    AIAnswerResponse,
    AIQuestionRequest,
    InvoiceSummaryResponse,
)
from app.services import ai_service, invoice_service

router = APIRouter()


@router.post("/ask", response_model=AIAnswerResponse)
def ask(payload: AIQuestionRequest, db: Session = Depends(get_db)):
    """Answer a business question about invoices.

    Uses LLM if `LLM_API_KEY` and `LLM_MODEL` are set, otherwise rule-based.
    """
    return ai_service.answer_question(db, payload.question)


@router.post("/summarize-invoice/{invoice_id}", response_model=InvoiceSummaryResponse)
def summarize(invoice_id: int, db: Session = Depends(get_db)):
    invoice = invoice_service.get_invoice_or_404(db, invoice_id)
    return ai_service.summarize_invoice(db, invoice)
