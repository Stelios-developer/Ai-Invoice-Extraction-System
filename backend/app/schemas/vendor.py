"""Vendor schemas."""
from __future__ import annotations

from datetime import datetime
from typing import Optional

from pydantic import BaseModel, ConfigDict, Field


class VendorBase(BaseModel):
    name: str = Field(..., min_length=1, max_length=255)
    tax_id: Optional[str] = Field(None, max_length=64)
    country: Optional[str] = Field(None, max_length=64)


class VendorCreate(VendorBase):
    pass


class VendorRead(VendorBase):
    model_config = ConfigDict(from_attributes=True)

    id: int
    normalized_name: str
    created_at: datetime
    updated_at: datetime


class VendorWithStats(VendorRead):
    total_spent: float = 0.0
    invoice_count: int = 0
    average_invoice_amount: float = 0.0
