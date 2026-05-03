"""Unit tests for the cleaning / validation pipeline."""
from datetime import date

import pytest

from app.services.data_cleaning import (
    clean_extracted_invoice,
    infer_missing_amounts,
    normalize_category,
    normalize_payment_status,
    normalize_vendor_name,
    standardize_vendor_name,
    validate_invoice,
)
from app.utils.date_utils import parse_date
from app.utils.money_utils import amounts_match, clean_amount, detect_currency


class TestCleanAmount:
    @pytest.mark.parametrize("value,expected", [
        ("1,234.56", 1234.56),
        ("1.234,56", 1234.56),
        ("€1,000.00", 1000.0),
        ("$ 99.99", 99.99),
        ("1234", 1234.0),
        ("(123.45)", -123.45),
        ("12,34", 12.34),       # EU style decimal
        (None, None),
        ("", None),
        ("not a number", None),
    ])
    def test_parses(self, value, expected):
        assert clean_amount(value) == expected


class TestParseDate:
    @pytest.mark.parametrize("value,expected", [
        ("2024-01-15", date(2024, 1, 15)),
        ("15/01/2024", date(2024, 1, 15)),
        ("15-01-2024", date(2024, 1, 15)),
        ("2024/01/15", date(2024, 1, 15)),
        ("15 Jan 2024", date(2024, 1, 15)),
        ("January 15, 2024", date(2024, 1, 15)),
        ("", None),
        ("nope", None),
        (None, None),
    ])
    def test_parses(self, value, expected):
        assert parse_date(value) == expected


def test_currency_detection():
    assert detect_currency("Total: €100.00") == "EUR"
    assert detect_currency("Total: $100.00") == "USD"
    assert detect_currency("Total: £100.00") == "GBP"
    assert detect_currency("Total: 100 USD") == "USD"
    assert detect_currency("nothing") is None


def test_normalize_payment_status():
    assert normalize_payment_status("PAID") == "paid"
    assert normalize_payment_status("Settled") == "paid"
    assert normalize_payment_status("outstanding") == "unpaid"
    assert normalize_payment_status("late") == "overdue"
    assert normalize_payment_status("") == "pending"
    assert normalize_payment_status(None) == "pending"


def test_normalize_vendor_name():
    assert normalize_vendor_name("Microsoft Ltd") == "microsoft"
    assert normalize_vendor_name("Microsoft, Inc.") == "microsoft"
    assert normalize_vendor_name("Acme  Corp") == "acme"
    assert normalize_vendor_name("Acme GmbH") == "acme"
    assert normalize_vendor_name("") == ""


def test_standardize_vendor_name():
    assert standardize_vendor_name("microsoft  corp") == "Microsoft Corp"


def test_normalize_category_keyword():
    assert normalize_category(None, "AWS bill for EC2") == "Cloud"
    assert normalize_category("Software") == "Software"
    assert normalize_category(None, "Vodafone monthly") == "Telecommunications"
    assert normalize_category(None, "random") == "Other"


def test_infer_missing_amounts():
    s, v, t, warns = infer_missing_amounts(100.0, 24.0, None)
    assert t == 124.0 and warns
    s, v, t, _ = infer_missing_amounts(None, 24.0, 124.0)
    assert s == 100.0
    s, v, t, _ = infer_missing_amounts(100.0, None, 124.0)
    assert v == 24.0


def test_amounts_match_tolerance():
    assert amounts_match(124.0, 124.005, tolerance=0.01)
    assert not amounts_match(124.0, 125.0, tolerance=0.01)


def test_validate_invoice_valid():
    res = validate_invoice({
        "invoice_number": "INV-1",
        "vendor_name": "Acme",
        "total_amount": 100.0,
        "subtotal_amount": 80.0,
        "vat_amount": 20.0,
        "invoice_date": date(2024, 1, 1),
        "due_date": date(2024, 2, 1),
    })
    assert res.is_valid
    assert not res.errors


def test_validate_invoice_missing_required():
    res = validate_invoice({"vendor_name": "Acme", "total_amount": 100.0})
    assert not res.is_valid
    assert any("invoice_number" in e for e in res.errors)


def test_validate_invoice_total_reconciliation_warning():
    res = validate_invoice({
        "invoice_number": "INV-1",
        "vendor_name": "Acme",
        "subtotal_amount": 80.0,
        "vat_amount": 20.0,
        "total_amount": 200.0,  # mismatch
    })
    assert res.is_valid  # warnings only
    assert any("reconcile" in w for w in res.warnings)


def test_clean_extracted_invoice_full_pipeline():
    cleaned = clean_extracted_invoice({
        "invoice_number": " inv-2024-001 ",
        "vendor_name": "Microsoft Ltd",
        "vendor_tax_id": "el123 456 789",
        "invoice_date": "2024-01-15",
        "due_date": "15/02/2024",
        "currency": "eur",
        "subtotal_amount": "1.000,00",
        "vat_amount": "240.00",
        "total_amount": None,  # to be inferred
        "payment_status": "settled",
        "category": None,
        "raw_text": "AWS bill",
        "line_items": [
            {"description": "M365", "quantity": "10", "unit_price": "8,00",
             "vat_rate": "24", "line_total": ""},
        ],
    })
    assert cleaned["invoice_number"] == "INV-2024-001"
    assert cleaned["vendor_name"] == "Microsoft Ltd"
    assert cleaned["vendor_tax_id"] == "EL123456789"
    assert cleaned["invoice_date"] == date(2024, 1, 15)
    assert cleaned["due_date"] == date(2024, 2, 15)
    assert cleaned["currency"] == "EUR"
    assert cleaned["subtotal_amount"] == 1000.0
    assert cleaned["vat_amount"] == 240.0
    assert cleaned["total_amount"] == 1240.0
    assert cleaned["payment_status"] == "paid"
    assert cleaned["category"] == "Cloud"  # from raw_text "AWS bill"
    assert len(cleaned["line_items"]) == 1
    li = cleaned["line_items"][0]
    assert li["quantity"] == 10.0
    assert li["unit_price"] == 8.0
