"""Vendor REST endpoints."""
from __future__ import annotations

from typing import List

from fastapi import APIRouter, Depends, Query
from sqlalchemy import desc, func, select
from sqlalchemy.orm import Session

from app.api.deps import get_db
from app.core.exceptions import NotFoundError
from app.models.invoice import Invoice
from app.models.vendor import Vendor
from app.schemas.invoice import InvoiceListItem
from app.schemas.vendor import VendorRead, VendorWithStats

router = APIRouter()


@router.get("", response_model=List[VendorWithStats])
def list_vendors(
    db: Session = Depends(get_db),
    limit: int = Query(100, ge=1, le=500),
):
    rows = db.execute(
        select(
            Vendor,
            func.coalesce(func.sum(Invoice.total_amount), 0.0).label("total_spent"),
            func.count(Invoice.id).label("invoice_count"),
        )
        .outerjoin(Invoice, Invoice.vendor_id == Vendor.id)
        .group_by(Vendor.id)
        .order_by(desc("total_spent"))
        .limit(limit)
    ).all()

    out: List[VendorWithStats] = []
    for vendor, total_spent, invoice_count in rows:
        cnt = int(invoice_count or 0)
        total = float(total_spent or 0)
        data = VendorRead.model_validate(vendor).model_dump()
        data.update(
            total_spent=round(total, 2),
            invoice_count=cnt,
            average_invoice_amount=round(total / cnt, 2) if cnt else 0.0,
        )
        out.append(VendorWithStats(**data))
    return out


@router.get("/{vendor_id}", response_model=VendorRead)
def get_vendor(vendor_id: int, db: Session = Depends(get_db)):
    vendor = db.get(Vendor, vendor_id)
    if not vendor:
        raise NotFoundError(f"Vendor {vendor_id} not found")
    return VendorRead.model_validate(vendor)


@router.get("/{vendor_id}/invoices", response_model=List[InvoiceListItem])
def get_vendor_invoices(vendor_id: int, db: Session = Depends(get_db)):
    vendor = db.get(Vendor, vendor_id)
    if not vendor:
        raise NotFoundError(f"Vendor {vendor_id} not found")
    invoices = db.execute(
        select(Invoice).where(Invoice.vendor_id == vendor_id)
        .order_by(desc(Invoice.invoice_date))
    ).scalars().all()
    return [InvoiceListItem.model_validate(i) for i in invoices]
