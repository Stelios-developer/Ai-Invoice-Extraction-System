"""OCR-ready image extractor.

By default OCR is NOT performed (no paid APIs / heavy ML deps). The class
returns a clear, non-fatal `ExtractionResult` describing what would happen
once OCR is wired in. To enable OCR, install pytesseract or easyocr and
implement `_run_ocr()` — see TODO markers below.
"""
from __future__ import annotations

from pathlib import Path

from app.core.logging import get_logger
from app.services.extractors.base import BaseExtractor, ExtractionResult
from app.services.extractors.pdf_extractor import (
    DATE_LABELED_RE,
    INVOICE_NUMBER_RE,
    SUBTOTAL_RE,
    TOTAL_RE,
    VAT_RE,
    _first_match,
    _guess_vendor_name,
)
from app.utils.money_utils import detect_currency

logger = get_logger(__name__)


def _try_open_image(file_path: Path) -> bool:
    """Validate that we can actually open the image."""
    try:
        from PIL import Image  # type: ignore
        with Image.open(str(file_path)) as img:
            img.verify()
        return True
    except Exception as e:
        logger.warning("PIL could not open image %s: %s", file_path, e)
        return False


def _run_ocr(file_path: Path) -> str:
    """Hook point — run OCR if a backend is available, else return ''.

    Detection order:
      1. pytesseract  -> if `tesseract` binary is installed
      2. easyocr      -> if installed
    Both are optional; the system never requires them.
    """
    # --- pytesseract ---------------------------------------------------
    try:
        import pytesseract  # type: ignore
        from PIL import Image  # type: ignore
        with Image.open(str(file_path)) as img:
            return pytesseract.image_to_string(img) or ""
    except Exception:
        pass
    # --- easyocr -------------------------------------------------------
    try:  # pragma: no cover - heavy optional dep
        import easyocr  # type: ignore
        reader = easyocr.Reader(["en"], gpu=False)
        result = reader.readtext(str(file_path), detail=0)
        return "\n".join(result)
    except Exception:
        pass
    # No OCR backend available
    return ""


class ImageExtractor(BaseExtractor):
    method = "image_ocr"

    def extract(self, file_path: Path) -> ExtractionResult:
        if not _try_open_image(file_path):
            return self.empty_result(self.method, "image", "Invalid or corrupt image file.")

        text = _run_ocr(file_path)
        if not text.strip():
            # OCR backend not configured — return a clear, non-fatal preview.
            return ExtractionResult(
                invoices=[{
                    "invoice_number": None,
                    "vendor_name": None,
                    "vendor_tax_id": None,
                    "invoice_date": None,
                    "due_date": None,
                    "currency": "EUR",
                    "subtotal_amount": None,
                    "vat_amount": None,
                    "total_amount": None,
                    "payment_status": None,
                    "category": None,
                    "line_items": [],
                    "raw_text": "",
                    "confidence_score": 0.0,
                }],
                method=self.method,
                file_type="image",
                confidence_score=0.0,
                errors=[
                    "OCR is not configured. Install `pytesseract` (and the "
                    "Tesseract binary) or `easyocr` to enable image extraction. "
                    "The image file was accepted and stored."
                ],
            )

        # OCR returned text — re-use the PDF-style regex parsers.
        invoice_number = _first_match(INVOICE_NUMBER_RE, text)
        m = DATE_LABELED_RE.search(text)
        invoice_date = m.group(2).strip() if m else None
        total = _first_match(TOTAL_RE, text)
        subtotal = _first_match(SUBTOTAL_RE, text)
        vat = _first_match(VAT_RE, text)
        vendor_name = _guess_vendor_name(text)
        currency = detect_currency(text) or "EUR"

        present = sum(1 for v in (invoice_number, invoice_date, total, vendor_name) if v)
        confidence = round(min(0.9, present / 4.0), 2)  # Cap at 0.9 — OCR uncertainty.

        return ExtractionResult(
            invoices=[{
                "invoice_number": invoice_number,
                "vendor_name": vendor_name,
                "vendor_tax_id": None,
                "invoice_date": invoice_date,
                "due_date": None,
                "currency": currency,
                "subtotal_amount": subtotal,
                "vat_amount": vat,
                "total_amount": total,
                "payment_status": None,
                "category": None,
                "line_items": [],
                "raw_text": text,
                "confidence_score": confidence,
            }],
            method=self.method,
            file_type="image",
            confidence_score=confidence,
        )
