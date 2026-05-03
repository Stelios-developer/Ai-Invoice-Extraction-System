"""Data cleaning, normalization, validation and duplicate detection.

This module is intentionally pure (no I/O) so it can be exhaustively unit tested.
It is shared by every extractor (PDF, CSV, Image) so all data lands in the DB
in a normalized form regardless of source.
"""
from __future__ import annotations

import re
from datetime import date
from typing import Dict, List, Optional, Tuple

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.invoice import Invoice
from app.models.vendor import Vendor
from app.schemas.common import ValidationResult
from app.utils.date_utils import parse_date
from app.utils.money_utils import amounts_match, clean_amount, round_money

# --- Vendor normalization ------------------------------------------------

_VENDOR_SUFFIXES = (
    "ltd", "limited", "llc", "inc", "incorporated", "co", "corp",
    "corporation", "gmbh", "ag", "sa", "ae", "ike", "ltda", "bv",
    "plc", "kg", "oy", "spa", "srl", "ab", "as",
)
_PUNCT_RE = re.compile(r"[^\w\s]")
_WS_RE = re.compile(r"\s+")


def normalize_vendor_name(name: Optional[str]) -> str:
    """Lowercase, strip punctuation, drop common legal suffixes, collapse whitespace."""
    if not name:
        return ""
    s = _PUNCT_RE.sub(" ", str(name)).lower()
    tokens = [t for t in _WS_RE.split(s) if t]
    while tokens and tokens[-1] in _VENDOR_SUFFIXES:
        tokens.pop()
    return " ".join(tokens).strip()


def standardize_vendor_name(name: Optional[str]) -> str:
    """Title-case display version, with whitespace cleaned up."""
    if not name:
        return ""
    return _WS_RE.sub(" ", str(name).strip()).title()


# --- Status / category normalization ------------------------------------

_VALID_STATUSES = {"paid", "unpaid", "overdue", "pending"}
_STATUS_ALIASES = {
    "complete": "paid",
    "completed": "paid",
    "settled": "paid",
    "open": "unpaid",
    "outstanding": "unpaid",
    "due": "unpaid",
    "late": "overdue",
    "in_progress": "pending",
    "processing": "pending",
    "draft": "pending",
}


def normalize_payment_status(value: Optional[str]) -> str:
    if not value:
        return "pending"
    s = str(value).strip().lower().replace(" ", "_").replace("-", "_")
    if s in _VALID_STATUSES:
        return s
    return _STATUS_ALIASES.get(s, "pending")


_VALID_CATEGORIES = {
    "Software", "Cloud", "Telecommunications", "Office Supplies",
    "Travel", "Marketing", "Consulting", "Utilities", "Other",
}
_CATEGORY_KEYWORDS = {
    "Software": ["software", "saas", "subscription", "license", "adobe", "atlassian", "slack", "notion"],
    "Cloud": ["aws", "amazon web services", "google cloud", "gcp", "azure", "dropbox"],
    "Telecommunications": ["telecom", "vodafone", "cosmote", "internet", "phone", "mobile"],
    "Office Supplies": ["office", "supplies", "stationery", "paper", "printer"],
    "Travel": ["travel", "flight", "airline", "hotel", "uber", "taxi"],
    "Marketing": ["marketing", "ads", "advertising", "campaign", "canva"],
    "Consulting": ["consulting", "advisory", "services"],
    "Utilities": ["electricity", "gas", "water", "utility"],
}


def normalize_category(value: Optional[str], hint_text: Optional[str] = None) -> str:
    if value:
        v = str(value).strip().title()
        if v in _VALID_CATEGORIES:
            return v
    haystack = " ".join(filter(None, [value or "", hint_text or ""])).lower()
    for cat, kws in _CATEGORY_KEYWORDS.items():
        if any(kw in haystack for kw in kws):
            return cat
    return "Other"


# --- Field-level cleaning ------------------------------------------------

def clean_invoice_number(value: Optional[str]) -> Optional[str]:
    if not value:
        return None
    return _WS_RE.sub(" ", str(value).strip()).upper()


def clean_tax_id(value: Optional[str]) -> Optional[str]:
    if not value:
        return None
    s = str(value).strip().upper()
    s = re.sub(r"\s+", "", s)
    return s or None


def infer_missing_amounts(
    subtotal: Optional[float],
    vat: Optional[float],
    total: Optional[float],
) -> Tuple[Optional[float], Optional[float], Optional[float], List[str]]:
    """If one of subtotal/vat/total is missing, infer it from the others."""
    warnings: List[str] = []
    s = round_money(subtotal)
    v = round_money(vat)
    t = round_money(total)

    if t is None and s is not None and v is not None:
        t = round_money(s + v)
        warnings.append("total_amount inferred from subtotal + VAT")
    if s is None and t is not None and v is not None:
        s = round_money(t - v)
        warnings.append("subtotal_amount inferred from total - VAT")
    if v is None and t is not None and s is not None:
        v = round_money(t - s)
        warnings.append("vat_amount inferred from total - subtotal")
    return s, v, t, warnings


# --- Validation ----------------------------------------------------------

def validate_invoice(data: Dict) -> ValidationResult:
    """Validate a normalized invoice dictionary.

    Returns a structured `ValidationResult`, never raises.
    """
    warnings: List[str] = []
    errors: List[str] = []

    if not data.get("invoice_number"):
        errors.append("invoice_number is required")
    if not data.get("vendor_name"):
        errors.append("vendor_name is required")

    total = data.get("total_amount")
    if total is None:
        errors.append("total_amount is required")
    elif total < 0:
        warnings.append("total_amount is negative")

    if not data.get("invoice_date"):
        warnings.append("invoice_date is missing")
    if not data.get("due_date"):
        warnings.append("due_date is missing")

    subtotal = data.get("subtotal_amount")
    vat = data.get("vat_amount")
    if subtotal is not None and vat is not None and total is not None:
        if not amounts_match(subtotal + vat, total, tolerance=0.05):
            warnings.append(
                f"Totals don't reconcile: {subtotal} + {vat} != {total}"
            )

    # Suspicious amounts heuristic
    if total is not None and total > 1_000_000:
        warnings.append("total_amount exceeds 1,000,000 — please review")

    return ValidationResult(
        is_valid=len(errors) == 0,
        warnings=warnings,
        errors=errors,
    )


# --- Duplicate detection -------------------------------------------------

def find_duplicate_invoice(
    db: Session,
    invoice_number: Optional[str],
    vendor_name: Optional[str],
    invoice_date: Optional[date],
) -> Optional[Invoice]:
    """Return an existing invoice matching (number, vendor, date) — or None."""
    if not invoice_number or not vendor_name:
        return None
    norm_vendor = normalize_vendor_name(vendor_name)
    stmt = (
        select(Invoice)
        .join(Vendor)
        .where(
            Invoice.invoice_number == invoice_number,
            Vendor.normalized_name == norm_vendor,
        )
    )
    if invoice_date is not None:
        stmt = stmt.where(Invoice.invoice_date == invoice_date)
    return db.execute(stmt).scalars().first()


# --- High-level cleaning -------------------------------------------------

def clean_extracted_invoice(raw: Dict) -> Dict:
    """Run the full normalization pipeline on a raw extractor dict."""
    cleaned: Dict = {}

    cleaned["invoice_number"] = clean_invoice_number(raw.get("invoice_number"))
    cleaned["vendor_name"] = standardize_vendor_name(raw.get("vendor_name"))
    cleaned["vendor_tax_id"] = clean_tax_id(raw.get("vendor_tax_id"))
    cleaned["invoice_date"] = parse_date(raw.get("invoice_date"))
    cleaned["due_date"] = parse_date(raw.get("due_date"))
    cleaned["currency"] = (raw.get("currency") or "EUR").upper()[:8]

    s, v, t, infer_warnings = infer_missing_amounts(
        clean_amount(raw.get("subtotal_amount")),
        clean_amount(raw.get("vat_amount")),
        clean_amount(raw.get("total_amount")),
    )
    cleaned["subtotal_amount"] = s
    cleaned["vat_amount"] = v
    cleaned["total_amount"] = t

    cleaned["payment_status"] = normalize_payment_status(raw.get("payment_status"))
    cleaned["category"] = normalize_category(raw.get("category"), raw.get("raw_text"))

    line_items = []
    for li in raw.get("line_items") or []:
        qty = clean_amount(li.get("quantity")) or 1.0
        up = clean_amount(li.get("unit_price")) or 0.0
        vr = clean_amount(li.get("vat_rate")) or 0.0
        lt = clean_amount(li.get("line_total"))
        if lt is None:
            lt = round_money(qty * up * (1 + vr / 100.0))
        desc = (li.get("description") or "").strip() or "Item"
        line_items.append({
            "description": desc,
            "quantity": qty,
            "unit_price": up,
            "vat_rate": vr,
            "line_total": lt or 0.0,
        })
    cleaned["line_items"] = line_items
    cleaned["raw_text"] = raw.get("raw_text")
    cleaned["confidence_score"] = raw.get("confidence_score")
    cleaned["_warnings"] = infer_warnings
    return cleaned
