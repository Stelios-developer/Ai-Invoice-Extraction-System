"""CSV batch extractor — one row per line item, grouped by invoice number."""
from __future__ import annotations

from collections import defaultdict
from pathlib import Path
from typing import Any, Dict, List

import pandas as pd

from app.core.logging import get_logger
from app.services.extractors.base import BaseExtractor, ExtractionResult

logger = get_logger(__name__)


REQUIRED_COLUMNS = {
    "invoice_number",
    "vendor_name",
    "invoice_date",
    "total_amount",
}


class CSVExtractor(BaseExtractor):
    method = "csv_import"

    def extract(self, file_path: Path) -> ExtractionResult:
        try:
            df = pd.read_csv(file_path, dtype=str, keep_default_na=False)
        except Exception as e:
            return self.empty_result(self.method, "csv", f"Failed to read CSV: {e}")

        df.columns = [c.strip().lower().replace(" ", "_") for c in df.columns]
        missing = REQUIRED_COLUMNS - set(df.columns)
        if missing:
            return self.empty_result(
                self.method, "csv",
                f"CSV missing required columns: {sorted(missing)}",
            )

        # Group rows by invoice_number to gather line items per invoice.
        grouped: Dict[str, List[Dict[str, Any]]] = defaultdict(list)
        for row in df.to_dict(orient="records"):
            key = (row.get("invoice_number") or "").strip()
            if not key:
                continue
            grouped[key].append(row)

        invoices: List[Dict[str, Any]] = []
        for invoice_number, rows in grouped.items():
            head = rows[0]
            line_items = []
            for r in rows:
                desc = r.get("description") or "Item"
                line_items.append({
                    "description": desc,
                    "quantity": r.get("quantity"),
                    "unit_price": r.get("unit_price"),
                    "vat_rate": r.get("vat_rate"),
                    "line_total": r.get("line_total"),
                })

            invoice: Dict[str, Any] = {
                "invoice_number": invoice_number,
                "vendor_name": head.get("vendor_name"),
                "vendor_tax_id": head.get("vendor_tax_id"),
                "invoice_date": head.get("invoice_date"),
                "due_date": head.get("due_date"),
                "currency": (head.get("currency") or "EUR"),
                "subtotal_amount": head.get("subtotal_amount"),
                "vat_amount": head.get("vat_amount"),
                "total_amount": head.get("total_amount"),
                "payment_status": head.get("payment_status"),
                "category": head.get("category"),
                "line_items": line_items,
                "raw_text": None,
                "confidence_score": 1.0,  # Structured input
            }
            invoices.append(invoice)

        return ExtractionResult(
            invoices=invoices,
            method=self.method,
            file_type="csv",
            confidence_score=1.0 if invoices else 0.0,
        )
