"""High-level orchestration for invoice ingestion, querying and updates.

Layered design: this is the only place that mutates `Invoice` rows. Routes
just translate HTTP <-> service calls.
"""
from __future__ import annotations

from datetime import date, datetime
from typing import List, Optional, Tuple

from sqlalchemy import asc, desc, func, or_, select
from sqlalchemy.orm import Session, joinedload

from app.core.exceptions import (
    DuplicateInvoiceError,
    ExtractionError,
    NotFoundError,
)
from app.core.logging import get_logger
from app.models.extraction_log import ExtractionLog
from app.models.invoice import Invoice
from app.models.line_item import InvoiceLineItem
from app.models.vendor import Vendor
from app.schemas.invoice import CSVImportResult, InvoiceUpdate
from app.services.data_cleaning import (
    clean_extracted_invoice,
    find_duplicate_invoice,
    validate_invoice,
)
from app.services.extractors.base import ExtractionResult
from app.services.vendor_service import get_or_create_vendor

logger = get_logger(__name__)


# --- Persistence ---------------------------------------------------------

def _persist_one(
    db: Session,
    raw: dict,
    *,
    source_filename: Optional[str],
    file_type: Optional[str],
    extraction_method: str,
    raise_on_duplicate: bool = True,
) -> Tuple[Optional[Invoice], List[str]]:
    """Clean -> validate -> dedupe -> persist. Returns (invoice|None, warnings)."""
    cleaned = clean_extracted_invoice(raw)
    warnings = list(cleaned.pop("_warnings", []))

    validation = validate_invoice(cleaned)
    warnings.extend(validation.warnings)
    if not validation.is_valid:
        msg = "; ".join(validation.errors)
        raise ExtractionError(f"Invoice validation failed: {msg}")

    duplicate = find_duplicate_invoice(
        db,
        invoice_number=cleaned["invoice_number"],
        vendor_name=cleaned["vendor_name"],
        invoice_date=cleaned["invoice_date"],
    )
    if duplicate is not None:
        if raise_on_duplicate:
            raise DuplicateInvoiceError(
                f"Invoice {cleaned['invoice_number']} already exists for vendor "
                f"'{cleaned['vendor_name']}' on {cleaned['invoice_date']}"
            )
        return None, warnings + ["Duplicate invoice — skipped"]

    vendor = get_or_create_vendor(
        db,
        name=cleaned["vendor_name"],
        tax_id=cleaned.get("vendor_tax_id"),
    )

    invoice = Invoice(
        invoice_number=cleaned["invoice_number"],
        vendor_id=vendor.id,
        invoice_date=cleaned["invoice_date"],
        due_date=cleaned["due_date"],
        currency=cleaned["currency"],
        subtotal_amount=cleaned["subtotal_amount"],
        vat_amount=cleaned["vat_amount"],
        total_amount=cleaned["total_amount"] or 0.0,
        payment_status=cleaned["payment_status"],
        category=cleaned["category"],
        raw_text=cleaned.get("raw_text"),
        source_filename=source_filename,
        file_type=file_type,
        extraction_confidence=cleaned.get("confidence_score"),
    )
    db.add(invoice)
    db.flush()

    for li in cleaned["line_items"]:
        db.add(InvoiceLineItem(invoice_id=invoice.id, **li))

    log = ExtractionLog(
        invoice_id=invoice.id,
        source_filename=source_filename or "",
        file_type=file_type or "",
        extraction_method=extraction_method,
        confidence_score=cleaned.get("confidence_score"),
        status="success" if not warnings else "partial_success",
        error_message="; ".join(warnings) if warnings else None,
    )
    db.add(log)
    return invoice, warnings


def persist_extraction(
    db: Session,
    result: ExtractionResult,
    *,
    source_filename: str,
) -> Invoice:
    """Persist a single-invoice extraction (PDF / image) and commit."""
    if not result.invoices:
        log = ExtractionLog(
            source_filename=source_filename,
            file_type=result.file_type,
            extraction_method=result.method,
            confidence_score=result.confidence_score,
            status="failed",
            error_message="; ".join(result.errors) or "No invoice extracted.",
        )
        db.add(log)
        db.commit()
        raise ExtractionError("; ".join(result.errors) or "No invoice extracted.")

    raw = result.invoices[0]
    try:
        invoice, _ = _persist_one(
            db,
            raw,
            source_filename=source_filename,
            file_type=result.file_type,
            extraction_method=result.method,
            raise_on_duplicate=True,
        )
    except Exception:
        db.rollback()
        raise
    db.commit()
    db.refresh(invoice)
    return invoice


def import_csv_extraction(
    db: Session,
    result: ExtractionResult,
    *,
    source_filename: str,
) -> CSVImportResult:
    """Persist a CSV extraction containing many invoices.

    Skips duplicates rather than raising — typical batch-import semantics.
    """
    created: List[int] = []
    skipped = 0
    errors: List[str] = []

    for raw in result.invoices:
        try:
            invoice, _ = _persist_one(
                db,
                raw,
                source_filename=source_filename,
                file_type=result.file_type,
                extraction_method=result.method,
                raise_on_duplicate=False,
            )
            if invoice is None:
                skipped += 1
            else:
                created.append(invoice.id)
        except Exception as e:  # capture per-row, keep going
            errors.append(f"{raw.get('invoice_number')}: {e}")

    db.commit()
    return CSVImportResult(
        created_invoices=len(created),
        skipped_duplicates=skipped,
        errors=errors,
        invoice_ids=created,
    )


# --- Reads ---------------------------------------------------------------

def get_invoice_or_404(db: Session, invoice_id: int) -> Invoice:
    invoice = db.execute(
        select(Invoice)
        .where(Invoice.id == invoice_id)
        .options(joinedload(Invoice.vendor), joinedload(Invoice.line_items))
    ).unique().scalar_one_or_none()
    if invoice is None:
        raise NotFoundError(f"Invoice {invoice_id} not found")
    return invoice


def list_invoices(
    db: Session,
    *,
    page: int = 1,
    page_size: int = 20,
    search: Optional[str] = None,
    vendor_id: Optional[int] = None,
    payment_status: Optional[str] = None,
    category: Optional[str] = None,
    date_from: Optional[date] = None,
    date_to: Optional[date] = None,
    sort: str = "invoice_date",
    order: str = "desc",
) -> Tuple[List[Invoice], int]:
    page = max(1, page)
    page_size = max(1, min(100, page_size))

    stmt = select(Invoice).join(Vendor).options(joinedload(Invoice.vendor))
    if search:
        like = f"%{search.lower()}%"
        stmt = stmt.where(or_(
            func.lower(Invoice.invoice_number).like(like),
            func.lower(Vendor.name).like(like),
        ))
    if vendor_id is not None:
        stmt = stmt.where(Invoice.vendor_id == vendor_id)
    if payment_status:
        stmt = stmt.where(Invoice.payment_status == payment_status)
    if category:
        stmt = stmt.where(Invoice.category == category)
    if date_from:
        stmt = stmt.where(Invoice.invoice_date >= date_from)
    if date_to:
        stmt = stmt.where(Invoice.invoice_date <= date_to)

    sort_col = {
        "invoice_date": Invoice.invoice_date,
        "total_amount": Invoice.total_amount,
        "invoice_number": Invoice.invoice_number,
        "created_at": Invoice.created_at,
    }.get(sort, Invoice.invoice_date)
    stmt = stmt.order_by(desc(sort_col) if order == "desc" else asc(sort_col))

    total = db.execute(
        select(func.count()).select_from(stmt.subquery())
    ).scalar_one()

    stmt = stmt.offset((page - 1) * page_size).limit(page_size)
    items = db.execute(stmt).unique().scalars().all()
    return items, total


def update_invoice(db: Session, invoice_id: int, payload: InvoiceUpdate) -> Invoice:
    invoice = get_invoice_or_404(db, invoice_id)
    data = payload.model_dump(exclude_unset=True)
    for key, value in data.items():
        setattr(invoice, key, value)
    invoice.updated_at = datetime.utcnow()
    db.commit()
    db.refresh(invoice)
    return invoice


def delete_invoice(db: Session, invoice_id: int) -> None:
    invoice = get_invoice_or_404(db, invoice_id)
    db.delete(invoice)
    db.commit()
