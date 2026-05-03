"""Invoice schemas."""
from __future__ import annotations

from datetime import date, datetime
from typing import List, Optional

from pydantic import BaseModel, ConfigDict, Field

from app.schemas.vendor import VendorRead


# --- Line Items ----------------------------------------------------------

class InvoiceLineItemBase(BaseModel):
    description: str = Field(..., min_length=1, max_length=512)
    quantity: float = 1.0
    unit_price: float = 0.0
    vat_rate: float = 0.0
    line_total: float


class InvoiceLineItemCreate(InvoiceLineItemBase):
    pass


class InvoiceLineItemRead(InvoiceLineItemBase):
    model_config = ConfigDict(from_attributes=True)

    id: int


# --- Invoices ------------------------------------------------------------

class InvoiceBase(BaseModel):
    invoice_number: str = Field(..., min_length=1, max_length=128)
    invoice_date: Optional[date] = None
    due_date: Optional[date] = None
    currency: str = "EUR"
    subtotal_amount: Optional[float] = None
    vat_amount: Optional[float] = None
    total_amount: float
    payment_status: str = "pending"
    category: Optional[str] = None


class InvoiceCreate(InvoiceBase):
    vendor_id: int
    line_items: List[InvoiceLineItemCreate] = Field(default_factory=list)


class InvoiceUpdate(BaseModel):
    invoice_number: Optional[str] = None
    invoice_date: Optional[date] = None
    due_date: Optional[date] = None
    currency: Optional[str] = None
    subtotal_amount: Optional[float] = None
    vat_amount: Optional[float] = None
    total_amount: Optional[float] = None
    payment_status: Optional[str] = None
    category: Optional[str] = None


class InvoiceRead(InvoiceBase):
    model_config = ConfigDict(from_attributes=True)

    id: int
    vendor: VendorRead
    line_items: List[InvoiceLineItemRead] = Field(default_factory=list)
    source_filename: Optional[str] = None
    file_type: Optional[str] = None
    extraction_confidence: Optional[float] = None
    created_at: datetime
    updated_at: datetime


class InvoiceListItem(BaseModel):
    """Lightweight version used for invoice tables."""
    model_config = ConfigDict(from_attributes=True)

    id: int
    invoice_number: str
    vendor: VendorRead
    invoice_date: Optional[date]
    due_date: Optional[date]
    currency: str
    total_amount: float
    payment_status: str
    category: Optional[str]
    created_at: datetime


class InvoiceRawText(BaseModel):
    invoice_id: int
    raw_text: Optional[str]


class ExtractedInvoicePreview(BaseModel):
    """Used by the extractor before persistence (e.g. dry-run preview)."""
    invoice_number: Optional[str] = None
    vendor_name: Optional[str] = None
    vendor_tax_id: Optional[str] = None
    invoice_date: Optional[date] = None
    due_date: Optional[date] = None
    currency: str = "EUR"
    subtotal_amount: Optional[float] = None
    vat_amount: Optional[float] = None
    total_amount: Optional[float] = None
    payment_status: Optional[str] = None
    category: Optional[str] = None
    line_items: List[InvoiceLineItemBase] = Field(default_factory=list)
    raw_text: Optional[str] = None
    confidence_score: Optional[float] = None


class CSVImportResult(BaseModel):
    created_invoices: int
    skipped_duplicates: int
    errors: List[str] = Field(default_factory=list)
    invoice_ids: List[int] = Field(default_factory=list)
