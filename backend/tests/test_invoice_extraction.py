"""Extractor and duplicate-detection tests (no real PDF/image needed)."""
from pathlib import Path

import pytest

from app.services.data_cleaning import find_duplicate_invoice
from app.services.extractors.csv_extractor import CSVExtractor
from app.services.extractors.image_extractor import ImageExtractor
from app.services.extractors.pdf_extractor import PDFExtractor


def test_csv_extractor_groups_lineitems(tmp_path: Path):
    csv = tmp_path / "sample.csv"
    csv.write_text(
        "invoice_number,vendor_name,invoice_date,due_date,currency,subtotal_amount,"
        "vat_amount,total_amount,payment_status,category,description,quantity,"
        "unit_price,vat_rate,line_total\n"
        "INV-1,Acme,2024-01-15,2024-02-15,EUR,100,24,124,paid,Software,Item A,1,100,24,100\n"
        "INV-1,Acme,2024-01-15,2024-02-15,EUR,100,24,124,paid,Software,Item B,2,50,24,100\n"
        "INV-2,Acme,2024-01-20,2024-02-20,EUR,50,12,62,unpaid,Software,Item C,1,50,24,50\n",
        encoding="utf-8",
    )
    result = CSVExtractor().extract(csv)
    assert len(result.invoices) == 2
    inv1 = next(i for i in result.invoices if i["invoice_number"] == "INV-1")
    assert len(inv1["line_items"]) == 2


def test_csv_extractor_missing_columns(tmp_path: Path):
    csv = tmp_path / "bad.csv"
    csv.write_text("foo,bar\n1,2\n", encoding="utf-8")
    result = CSVExtractor().extract(csv)
    assert result.invoices == []
    assert result.errors and "missing required columns" in result.errors[0]


def test_pdf_extractor_returns_helpful_error_on_empty(tmp_path: Path):
    """An invalid PDF (zero bytes) should yield a non-fatal error."""
    fake = tmp_path / "empty.pdf"
    fake.write_bytes(b"")
    result = PDFExtractor().extract(fake)
    assert result.invoices == []
    assert result.errors


def test_image_extractor_without_ocr(tmp_path: Path):
    """Image extractor should not crash when OCR is unavailable."""
    # Create a tiny valid PNG so PIL doesn't reject it.
    from PIL import Image  # type: ignore
    img_path = tmp_path / "tiny.png"
    Image.new("RGB", (10, 10), color="white").save(img_path)
    result = ImageExtractor().extract(img_path)
    # Either OCR worked (then invoices have data) or no OCR available (errors set).
    assert result.method == "image_ocr"
    assert isinstance(result.invoices, list)


def test_duplicate_detection(db_session):
    from datetime import date

    from app.models.invoice import Invoice
    from app.models.vendor import Vendor

    vendor = Vendor(name="Microsoft", normalized_name="microsoft", tax_id="EL1")
    db_session.add(vendor)
    db_session.flush()

    inv = Invoice(
        invoice_number="INV-1", vendor_id=vendor.id,
        invoice_date=date(2024, 1, 1), total_amount=100.0,
        currency="EUR", payment_status="paid",
    )
    db_session.add(inv)
    db_session.flush()

    found = find_duplicate_invoice(db_session, "INV-1", "Microsoft Ltd", date(2024, 1, 1))
    assert found is not None
    assert found.id == inv.id

    # Different date — no duplicate
    none_found = find_duplicate_invoice(db_session, "INV-1", "Microsoft", date(2024, 2, 1))
    assert none_found is None
