"""Text-based PDF invoice extractor using pdfplumber (fallback PyMuPDF).

Supports text-extractable PDFs only — scanned PDFs need OCR (see ImageExtractor).
A confidence score is computed from how many key fields were captured.
"""
from __future__ import annotations

import re
from pathlib import Path
from typing import Any, Dict, List, Optional

from app.core.logging import get_logger
from app.services.extractors.base import BaseExtractor, ExtractionResult
from app.utils.money_utils import detect_currency

logger = get_logger(__name__)


# Field-detection regexes
INVOICE_NUMBER_RE = re.compile(
    r"(?:invoice\s*(?:number|no|#)?|inv[. ]?#?)[:\s]*([A-Z0-9][A-Z0-9_\-/.]{2,40})",
    re.IGNORECASE,
)
DATE_LABELED_RE = re.compile(
    r"(invoice\s*date|issue\s*date|date)\s*[:\-]?\s*"
    r"([0-9]{1,4}[-/.][0-9]{1,2}[-/.][0-9]{1,4}|"
    r"[0-9]{1,2}\s+[A-Za-z]+\s+[0-9]{2,4})",
    re.IGNORECASE,
)
DUE_DATE_RE = re.compile(
    r"due\s*(?:date)?\s*[:\-]?\s*"
    r"([0-9]{1,4}[-/.][0-9]{1,2}[-/.][0-9]{1,4}|"
    r"[0-9]{1,2}\s+[A-Za-z]+\s+[0-9]{2,4})",
    re.IGNORECASE,
)
TOTAL_RE = re.compile(
    r"(?:grand\s*total|total\s*due|total\s*amount|amount\s*due|total)\s*[:\-]?\s*"
    r"[€$£]?\s*([\d.,]+)",
    re.IGNORECASE,
)
SUBTOTAL_RE = re.compile(
    r"(?:subtotal|net\s*amount|net)\s*[:\-]?\s*[€$£]?\s*([\d.,]+)",
    re.IGNORECASE,
)
VAT_RE = re.compile(
    r"(?:vat|tax)\s*(?:\d{1,2}%?)?\s*[:\-]?\s*[€$£]?\s*([\d.,]+)",
    re.IGNORECASE,
)
TAX_ID_RE = re.compile(
    r"(?:vat\s*id|tax\s*id|afm)\s*[:\-]?\s*([A-Z]{0,3}\d{6,12})",
    re.IGNORECASE,
)
VENDOR_LABEL_RE = re.compile(
    r"(?:from|vendor|supplier|billed\s*by)\s*[:\-]\s*([^\n]{2,80})",
    re.IGNORECASE,
)


def _read_text(file_path: Path) -> str:
    """Try pdfplumber first, fall back to PyMuPDF (fitz)."""
    try:
        import pdfplumber  # type: ignore
        with pdfplumber.open(str(file_path)) as pdf:
            pages = [page.extract_text() or "" for page in pdf.pages]
        return "\n".join(pages)
    except Exception as e:  # pragma: no cover - depends on pdfplumber install
        logger.warning("pdfplumber failed (%s) — trying PyMuPDF", e)
    try:
        import fitz  # type: ignore  # PyMuPDF
        with fitz.open(str(file_path)) as doc:
            return "\n".join(page.get_text() for page in doc)
    except Exception as e:  # pragma: no cover
        logger.error("PyMuPDF failed too: %s", e)
        return ""


def _first_match(pattern: re.Pattern, text: str, group: int = 1) -> Optional[str]:
    m = pattern.search(text)
    return m.group(group).strip() if m else None


def _guess_vendor_name(text: str) -> Optional[str]:
    """Simple heuristic: first non-empty line that doesn't look like an invoice header."""
    labeled = _first_match(VENDOR_LABEL_RE, text)
    if labeled:
        return labeled
    for line in text.splitlines():
        stripped = line.strip()
        if not stripped:
            continue
        if re.search(r"(invoice|receipt|bill|statement)", stripped, re.IGNORECASE):
            continue
        if len(stripped) < 3 or stripped[0].isdigit():
            continue
        return stripped[:80]
    return None


class PDFExtractor(BaseExtractor):
    """Strategy: text-based PDF parsing."""

    method = "pdf_text"

    def extract(self, file_path: Path) -> ExtractionResult:
        text = _read_text(file_path)
        if not text.strip():
            return self.empty_result(
                self.method, "pdf",
                "No extractable text found (scanned PDF — OCR not configured).",
            )

        invoice_number = _first_match(INVOICE_NUMBER_RE, text)
        invoice_date = None
        m = DATE_LABELED_RE.search(text)
        if m:
            invoice_date = m.group(2).strip()
        due_date = _first_match(DUE_DATE_RE, text)
        total = _first_match(TOTAL_RE, text)
        subtotal = _first_match(SUBTOTAL_RE, text)
        vat = _first_match(VAT_RE, text)
        tax_id = _first_match(TAX_ID_RE, text)
        vendor_name = _guess_vendor_name(text)

        currency = detect_currency(text) or "EUR"

        present = sum(1 for v in (invoice_number, invoice_date, total, vendor_name) if v)
        confidence = round(min(1.0, present / 4.0 + (0.1 if subtotal else 0.0) + (0.1 if vat else 0.0)), 2)

        invoice: Dict[str, Any] = {
            "invoice_number": invoice_number,
            "vendor_name": vendor_name,
            "vendor_tax_id": tax_id,
            "invoice_date": invoice_date,
            "due_date": due_date,
            "currency": currency,
            "subtotal_amount": subtotal,
            "vat_amount": vat,
            "total_amount": total,
            "payment_status": None,
            "category": None,
            "line_items": [],
            "raw_text": text,
            "confidence_score": confidence,
        }

        return ExtractionResult(
            invoices=[invoice],
            method=self.method,
            file_type="pdf",
            confidence_score=confidence,
        )
