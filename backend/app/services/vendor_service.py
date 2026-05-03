"""Vendor lookup / creation."""
from __future__ import annotations

from typing import Optional

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.vendor import Vendor
from app.services.data_cleaning import normalize_vendor_name, standardize_vendor_name


def get_or_create_vendor(
    db: Session,
    name: str,
    tax_id: Optional[str] = None,
    country: Optional[str] = None,
) -> Vendor:
    """Find an existing vendor by normalized name or tax_id, else create one."""
    if not name:
        raise ValueError("Vendor name is required.")

    normalized = normalize_vendor_name(name)
    display = standardize_vendor_name(name)

    stmt = select(Vendor).where(Vendor.normalized_name == normalized)
    vendor = db.execute(stmt).scalars().first()
    if vendor:
        # Backfill missing tax_id / country if we now know them
        if tax_id and not vendor.tax_id:
            vendor.tax_id = tax_id
        if country and not vendor.country:
            vendor.country = country
        return vendor

    if tax_id:
        stmt = select(Vendor).where(Vendor.tax_id == tax_id)
        vendor = db.execute(stmt).scalars().first()
        if vendor:
            return vendor

    vendor = Vendor(
        name=display,
        normalized_name=normalized,
        tax_id=tax_id,
        country=country,
    )
    db.add(vendor)
    db.flush()  # Need an ID before committing
    return vendor
