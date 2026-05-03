"""Invoice REST endpoints.

Routes are thin: they translate HTTP <-> service calls. All business logic
lives under `app/services/`.
"""
from __future__ import annotations

from datetime import date
from math import ceil
from pathlib import Path
from typing import Optional

from fastapi import APIRouter, Depends, File, Query, UploadFile, status
from sqlalchemy.orm import Session

from app.api.deps import get_db
from app.core.config import settings
from app.core.exceptions import ExtractionError, UnsupportedFileError
from app.core.logging import get_logger
from app.schemas.common import PaginatedResponse, PaginationMeta
from app.schemas.invoice import (
    CSVImportResult,
    InvoiceListItem,
    InvoiceRawText,
    InvoiceRead,
    InvoiceUpdate,
)
from app.services import invoice_service
from app.services.invoice_extractor import extract_from_file, get_extractor_for
from app.utils.file_utils import (
    save_upload_bytes,
    validate_extension,
    validate_size,
)

logger = get_logger(__name__)
router = APIRouter()


# --- Upload --------------------------------------------------------------

@router.post(
    "/upload",
    status_code=status.HTTP_201_CREATED,
    summary="Upload an invoice file (PDF / image / CSV) and extract its data.",
)
async def upload_invoice(
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
):
    """Accepts a single PDF/PNG/JPG/JPEG/CSV file.

    - PDF/image -> extract one invoice and return it as `InvoiceRead`.
    - CSV       -> batch import and return `CSVImportResult`.
    """
    if not file.filename:
        raise UnsupportedFileError("Missing filename.")

    ext = validate_extension(file.filename)
    content = await file.read()
    validate_size(len(content))

    saved_path: Path = save_upload_bytes(content, file.filename)
    logger.info("Saved upload to %s", saved_path)

    extractor = get_extractor_for(file.filename)
    result = extractor.extract(saved_path)

    if ext == "csv":
        return invoice_service.import_csv_extraction(
            db, result, source_filename=saved_path.name
        )

    invoice = invoice_service.persist_extraction(
        db, result, source_filename=saved_path.name
    )
    return InvoiceRead.model_validate(invoice)


# --- List / Detail / CRUD -----------------------------------------------

@router.get(
    "",
    response_model=PaginatedResponse[InvoiceListItem],
    summary="List invoices with search, filters, sorting and pagination.",
)
def list_invoices(
    db: Session = Depends(get_db),
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    search: Optional[str] = None,
    vendor_id: Optional[int] = None,
    payment_status: Optional[str] = None,
    category: Optional[str] = None,
    date_from: Optional[date] = None,
    date_to: Optional[date] = None,
    sort: str = Query("invoice_date"),
    order: str = Query("desc", pattern="^(asc|desc)$"),
):
    items, total = invoice_service.list_invoices(
        db,
        page=page, page_size=page_size,
        search=search, vendor_id=vendor_id,
        payment_status=payment_status, category=category,
        date_from=date_from, date_to=date_to,
        sort=sort, order=order,
    )
    return PaginatedResponse[InvoiceListItem](
        items=[InvoiceListItem.model_validate(i) for i in items],
        pagination=PaginationMeta(
            page=page, page_size=page_size, total=total,
            total_pages=ceil(total / page_size) if page_size else 0,
        ),
    )


@router.get("/{invoice_id}", response_model=InvoiceRead)
def get_invoice(invoice_id: int, db: Session = Depends(get_db)):
    invoice = invoice_service.get_invoice_or_404(db, invoice_id)
    return InvoiceRead.model_validate(invoice)


@router.put("/{invoice_id}", response_model=InvoiceRead)
def update_invoice(
    invoice_id: int, payload: InvoiceUpdate,
    db: Session = Depends(get_db),
):
    invoice = invoice_service.update_invoice(db, invoice_id, payload)
    return InvoiceRead.model_validate(invoice)


@router.delete("/{invoice_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_invoice(invoice_id: int, db: Session = Depends(get_db)):
    invoice_service.delete_invoice(db, invoice_id)
    return None


@router.get("/{invoice_id}/raw-text", response_model=InvoiceRawText)
def get_raw_text(invoice_id: int, db: Session = Depends(get_db)):
    invoice = invoice_service.get_invoice_or_404(db, invoice_id)
    return InvoiceRawText(invoice_id=invoice.id, raw_text=invoice.raw_text)


@router.get("/{invoice_id}/summary")
def get_summary(invoice_id: int, db: Session = Depends(get_db)):
    """Convenience endpoint — proxies to the AI service summarizer."""
    from app.services import ai_service
    invoice = invoice_service.get_invoice_or_404(db, invoice_id)
    return ai_service.summarize_invoice(db, invoice)
