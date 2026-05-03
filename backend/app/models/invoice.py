"""Invoice ORM model."""
from __future__ import annotations

from datetime import date, datetime
from typing import List, Optional

from sqlalchemy import (
    Date,
    DateTime,
    Float,
    ForeignKey,
    Index,
    String,
    Text,
    UniqueConstraint,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.database import Base


class Invoice(Base):
    __tablename__ = "invoices"

    id: Mapped[int] = mapped_column(primary_key=True, index=True)
    invoice_number: Mapped[str] = mapped_column(String(128), nullable=False, index=True)
    vendor_id: Mapped[int] = mapped_column(
        ForeignKey("vendors.id", ondelete="RESTRICT"), nullable=False, index=True
    )

    invoice_date: Mapped[Optional[date]] = mapped_column(Date, nullable=True, index=True)
    due_date: Mapped[Optional[date]] = mapped_column(Date, nullable=True)

    currency: Mapped[str] = mapped_column(String(8), nullable=False, default="EUR")

    subtotal_amount: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    vat_amount: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    total_amount: Mapped[float] = mapped_column(Float, nullable=False)

    payment_status: Mapped[str] = mapped_column(
        String(32), nullable=False, default="pending", index=True
    )
    category: Mapped[Optional[str]] = mapped_column(String(64), nullable=True, index=True)

    raw_text: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    source_filename: Mapped[Optional[str]] = mapped_column(String(512), nullable=True)
    file_type: Mapped[Optional[str]] = mapped_column(String(32), nullable=True)
    extraction_confidence: Mapped[Optional[float]] = mapped_column(Float, nullable=True)

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False,
    )

    vendor: Mapped["Vendor"] = relationship("Vendor", back_populates="invoices")  # noqa: F821
    line_items: Mapped[List["InvoiceLineItem"]] = relationship(  # noqa: F821
        "InvoiceLineItem",
        back_populates="invoice",
        cascade="all, delete-orphan",
        order_by="InvoiceLineItem.id",
    )
    extraction_logs: Mapped[List["ExtractionLog"]] = relationship(  # noqa: F821
        "ExtractionLog",
        back_populates="invoice",
        cascade="all, delete-orphan",
    )

    __table_args__ = (
        UniqueConstraint(
            "invoice_number", "vendor_id", "invoice_date",
            name="uq_invoice_number_vendor_date",
        ),
        Index("ix_invoices_payment_status_date", "payment_status", "invoice_date"),
    )

    def __repr__(self) -> str:  # pragma: no cover
        return f"<Invoice id={self.id} number={self.invoice_number!r} total={self.total_amount}>"
