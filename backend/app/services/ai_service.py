"""AI assistant service.

Two modes:
  - rule_based:  pattern matching + SQL queries; always available.
  - llm:         optional. Triggered only when LLM_API_KEY + LLM_MODEL are set.
                 The LLM never executes SQL — the backend pre-fetches data and
                 hands it to the LLM as context, which keeps the system safe.
"""
from __future__ import annotations

import calendar
import json
import re
from dataclasses import dataclass
from datetime import date, datetime
from typing import List, Optional, Tuple

from sqlalchemy import desc, func, select
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.logging import get_logger
from app.models.invoice import Invoice
from app.models.vendor import Vendor
from app.schemas.ai import AIAnswerResponse, AISource, InvoiceSummaryResponse

logger = get_logger(__name__)


# --- Helpers -------------------------------------------------------------

_MONTHS = {m.lower(): i for i, m in enumerate(calendar.month_name) if m}
_MONTHS.update({m.lower(): i for i, m in enumerate(calendar.month_abbr) if m})


def _format_money(value: float, currency: str = "EUR") -> str:
    symbol = {"EUR": "€", "USD": "$", "GBP": "£"}.get(currency, "")
    return f"{symbol}{value:,.2f}"


def _month_window(year: int, month: int) -> Tuple[date, date]:
    last_day = calendar.monthrange(year, month)[1]
    return date(year, month, 1), date(year, month, last_day)


def _parse_month_year(question: str) -> Optional[Tuple[int, int]]:
    q = question.lower()
    for name, idx in _MONTHS.items():
        m = re.search(rf"\b{name}\b\s+(\d{{4}})", q)
        if m:
            return idx, int(m.group(1))
    m = re.search(r"\b(\d{4})-(\d{1,2})\b", q)
    if m:
        return int(m.group(2)), int(m.group(1))
    return None


def _this_month_window() -> Tuple[date, date]:
    today = date.today()
    return _month_window(today.year, today.month)


def _this_year() -> int:
    return date.today().year


# --- Rule-based answers --------------------------------------------------

@dataclass
class _Answer:
    text: str
    confidence: float
    sources: List[AISource]


def _answer_total_this_month(db: Session) -> _Answer:
    start, end = _this_month_window()
    total = db.execute(
        select(func.coalesce(func.sum(Invoice.total_amount), 0.0))
        .where(Invoice.invoice_date >= start, Invoice.invoice_date <= end)
    ).scalar_one()
    label = start.strftime("%B %Y")
    return _Answer(
        text=f"You spent {_format_money(float(total))} in {label}.",
        confidence=0.85,
        sources=[],
    )


def _answer_top_vendor(db: Session) -> _Answer:
    row = db.execute(
        select(Vendor.name, func.coalesce(func.sum(Invoice.total_amount), 0.0).label("t"))
        .join(Invoice, Invoice.vendor_id == Vendor.id)
        .group_by(Vendor.name)
        .order_by(desc("t"))
        .limit(1)
    ).first()
    if not row:
        return _Answer("No invoices yet.", 0.5, [])
    return _Answer(
        text=f"Your top vendor is {row[0]} with total spend of {_format_money(float(row[1]))}.",
        confidence=0.9, sources=[],
    )


def _answer_top_n_vendors(db: Session, n: int = 5) -> _Answer:
    rows = db.execute(
        select(Vendor.name, func.coalesce(func.sum(Invoice.total_amount), 0.0).label("t"))
        .join(Invoice, Invoice.vendor_id == Vendor.id)
        .group_by(Vendor.name)
        .order_by(desc("t"))
        .limit(n)
    ).all()
    if not rows:
        return _Answer("No invoices yet.", 0.5, [])
    lines = [f"{i+1}. {r[0]} — {_format_money(float(r[1]))}" for i, r in enumerate(rows)]
    return _Answer("Top vendors by spend:\n" + "\n".join(lines), 0.9, [])


def _answer_total_vat(db: Session, year: Optional[int] = None) -> _Answer:
    stmt = select(func.coalesce(func.sum(Invoice.vat_amount), 0.0))
    if year is not None:
        stmt = stmt.where(
            Invoice.invoice_date >= date(year, 1, 1),
            Invoice.invoice_date <= date(year, 12, 31),
        )
    total = db.execute(stmt).scalar_one()
    label = f" in {year}" if year else ""
    return _Answer(
        text=f"You paid {_format_money(float(total))} in VAT{label}.",
        confidence=0.85, sources=[],
    )


def _answer_unpaid(db: Session) -> _Answer:
    rows = db.execute(
        select(Invoice).join(Vendor)
        .where(Invoice.payment_status.in_(["unpaid", "overdue"]))
        .order_by(desc(Invoice.total_amount))
        .limit(10)
    ).scalars().all()
    if not rows:
        return _Answer("Great news — no unpaid invoices.", 0.95, [])
    total = sum(float(r.total_amount or 0) for r in rows)
    sources = [AISource(invoice_id=r.id, invoice_number=r.invoice_number) for r in rows]
    listing = "\n".join(
        f"- {r.invoice_number} ({r.vendor.name}): {_format_money(float(r.total_amount or 0))} [{r.payment_status}]"
        for r in rows
    )
    return _Answer(
        text=f"You have {len(rows)} unpaid/overdue invoices totalling {_format_money(total)}:\n{listing}",
        confidence=0.9, sources=sources,
    )


def _answer_vendor_in_period(db: Session, vendor_query: str, my: Tuple[int, int]) -> _Answer:
    month, year = my
    start, end = _month_window(year, month)
    like = f"%{vendor_query.lower()}%"

    rows = db.execute(
        select(Invoice).join(Vendor)
        .where(
            func.lower(Vendor.name).like(like),
            Invoice.invoice_date >= start,
            Invoice.invoice_date <= end,
        )
    ).scalars().all()

    total = sum(float(r.total_amount or 0) for r in rows)
    label = start.strftime("%B %Y")
    if not rows:
        return _Answer(
            text=f"No invoices found for vendor matching '{vendor_query}' in {label}.",
            confidence=0.7, sources=[],
        )
    sources = [AISource(invoice_id=r.id, invoice_number=r.invoice_number) for r in rows]
    return _Answer(
        text=f"You spent {_format_money(total)} on '{vendor_query}' in {label} across {len(rows)} invoice(s).",
        confidence=0.92, sources=sources,
    )


_VENDOR_CTX = re.compile(
    r"(?:on|with|to|from)\s+([A-Za-z][A-Za-z0-9 &.'-]{1,40}?)\s+in\s+",
    re.IGNORECASE,
)


def rule_based_answer(db: Session, question: str) -> AIAnswerResponse:
    """Match a question to a known SQL-backed answer."""
    q = question.lower().strip()

    # Vendor in month/year
    my = _parse_month_year(q)
    if my:
        m = _VENDOR_CTX.search(q)
        if m:
            ans = _answer_vendor_in_period(db, m.group(1).strip(), my)
            return AIAnswerResponse(
                question=question, answer=ans.text,
                mode="rule_based", confidence=ans.confidence, sources=ans.sources,
            )

    if "this month" in q or "current month" in q:
        ans = _answer_total_this_month(db)
    elif "top" in q and "vendor" in q:
        n_match = re.search(r"top\s+(\d+)", q)
        n = int(n_match.group(1)) if n_match else 5
        ans = _answer_top_n_vendors(db, n=n)
    elif "highest" in q and "vendor" in q:
        ans = _answer_top_vendor(db)
    elif "vat" in q:
        year = None
        m = re.search(r"\b(20\d{2})\b", q)
        if m:
            year = int(m.group(1))
        ans = _answer_total_vat(db, year=year)
    elif "unpaid" in q or "overdue" in q or "outstanding" in q:
        ans = _answer_unpaid(db)
    else:
        ans = _Answer(
            text=(
                "I couldn't match that question to a known query. Try one of:\n"
                "• How much did we spend this month?\n"
                "• Which vendor has the highest total spending?\n"
                "• How much VAT did we pay in 2024?\n"
                "• Show unpaid invoices.\n"
                "• What are the top 5 vendors?\n"
                "• How much did we spend on Microsoft in March 2024?"
            ),
            confidence=0.3,
            sources=[],
        )

    return AIAnswerResponse(
        question=question,
        answer=ans.text,
        mode="rule_based",
        confidence=ans.confidence,
        sources=ans.sources,
    )


# --- Optional LLM mode --------------------------------------------------

def _llm_chat(messages: list[dict], *, max_tokens: int = 512) -> Optional[str]:
    """Call the configured LLM. Supports Anthropic and OpenAI-compatible endpoints.

    The LLM is given pre-fetched context only — it never executes SQL.
    """
    if not settings.llm_enabled:
        return None

    provider = (settings.LLM_PROVIDER or "").lower()
    is_anthropic = provider == "anthropic" or "anthropic.com" in (settings.LLM_BASE_URL or "")

    try:
        import httpx

        if is_anthropic:
            # Anthropic Messages API
            # Split system message out (Anthropic uses a top-level system param)
            system_content = ""
            user_messages = []
            for m in messages:
                if m["role"] == "system":
                    system_content = m["content"]
                else:
                    user_messages.append(m)

            url = "https://api.anthropic.com/v1/messages"
            payload: dict = {
                "model": settings.LLM_MODEL or "claude-haiku-4-5-20251001",
                "max_tokens": max_tokens,
                "messages": user_messages,
            }
            if system_content:
                payload["system"] = system_content

            headers = {
                "x-api-key": settings.LLM_API_KEY,
                "anthropic-version": "2023-06-01",
                "Content-Type": "application/json",
            }
            with httpx.Client(timeout=30.0) as client:
                r = client.post(url, json=payload, headers=headers)
                r.raise_for_status()
                data = r.json()
                return data["content"][0]["text"]

        else:
            # OpenAI-compatible endpoint
            base_url = settings.LLM_BASE_URL or "https://api.openai.com/v1"
            url = f"{base_url.rstrip('/')}/chat/completions"
            payload = {
                "model": settings.LLM_MODEL,
                "messages": messages,
                "temperature": 0.2,
                "max_tokens": max_tokens,
            }
            headers = {
                "Authorization": f"Bearer {settings.LLM_API_KEY}",
                "Content-Type": "application/json",
            }
            with httpx.Client(timeout=30.0) as client:
                r = client.post(url, json=payload, headers=headers)
                r.raise_for_status()
                data = r.json()
                return data["choices"][0]["message"]["content"]

    except Exception as e:  # pragma: no cover - network
        logger.warning("LLM call failed, falling back: %s", e)
        return None


def llm_answer(db: Session, question: str) -> Optional[AIAnswerResponse]:
    """Use LLM if configured, with backend-supplied context."""
    if not settings.llm_enabled:
        return None
    rule_answer = rule_based_answer(db, question)  # context for the LLM
    system = (
        "You are a finance analytics assistant. Use ONLY the provided context "
        "to answer questions about invoices and spending. If the context does "
        "not contain enough information, say so honestly."
    )
    user = (
        f"Question: {question}\n\n"
        f"Context (rule-based answer & sources):\n{rule_answer.answer}\n\n"
        "Improve the answer's wording, but keep all numbers exactly the same."
    )
    text = _llm_chat([
        {"role": "system", "content": system},
        {"role": "user", "content": user},
    ])
    if not text:
        return None
    return AIAnswerResponse(
        question=question, answer=text.strip(),
        mode="llm", confidence=min(1.0, rule_answer.confidence + 0.05),
        sources=rule_answer.sources,
    )


def answer_question(db: Session, question: str) -> AIAnswerResponse:
    return llm_answer(db, question) or rule_based_answer(db, question)


# --- Invoice summarization ----------------------------------------------

def summarize_invoice(db: Session, invoice: Invoice) -> InvoiceSummaryResponse:
    base_summary = (
        f"Invoice {invoice.invoice_number} from {invoice.vendor.name} "
        f"dated {invoice.invoice_date.isoformat() if invoice.invoice_date else 'unknown'} "
        f"for {_format_money(float(invoice.total_amount or 0), invoice.currency)} "
        f"({invoice.payment_status}). Category: {invoice.category or 'Other'}. "
        f"VAT: {_format_money(float(invoice.vat_amount or 0), invoice.currency)}."
    )

    if not settings.llm_enabled:
        return InvoiceSummaryResponse(
            invoice_id=invoice.id, summary=base_summary,
            mode="rule_based", confidence=0.8,
        )

    items_text = "; ".join(
        f"{li.description} (qty {li.quantity} @ {_format_money(float(li.unit_price), invoice.currency)})"
        for li in (invoice.line_items or [])[:8]
    )
    user = (
        "Write a 2-3 sentence executive summary of this invoice. Keep all "
        "amounts and dates exactly as given. Be neutral and factual.\n\n"
        f"{base_summary}\nLine items: {items_text or 'n/a'}"
    )
    text = _llm_chat([
        {"role": "system", "content": "You are a precise invoice summarizer."},
        {"role": "user", "content": user},
    ], max_tokens=200)
    if not text:
        return InvoiceSummaryResponse(
            invoice_id=invoice.id, summary=base_summary,
            mode="rule_based", confidence=0.8,
        )
    return InvoiceSummaryResponse(
        invoice_id=invoice.id, summary=text.strip(),
        mode="llm", confidence=0.9,
    )
