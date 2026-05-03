"""Analytics endpoints — KPIs, monthly, vendor, category, VAT, payment status."""
from __future__ import annotations

from datetime import date
from typing import List, Optional

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.api.deps import get_db
from app.schemas.analytics import (
    CategoryAnalytics,
    KPIResponse,
    MonthlyExpense,
    PaymentStatusAnalytics,
    RecentInvoice,
    VATSummary,
    VendorAnalytics,
)
from app.services import analytics_service

router = APIRouter()


@router.get("/kpis", response_model=KPIResponse)
def kpis(
    db: Session = Depends(get_db),
    date_from: Optional[date] = None,
    date_to: Optional[date] = None,
):
    return analytics_service.get_kpis(db, date_from=date_from, date_to=date_to)


@router.get("/monthly-expenses", response_model=List[MonthlyExpense])
def monthly_expenses(
    db: Session = Depends(get_db),
    date_from: Optional[date] = None,
    date_to: Optional[date] = None,
):
    return analytics_service.get_monthly_expenses(db, date_from=date_from, date_to=date_to)


@router.get("/vendors", response_model=List[VendorAnalytics])
def vendors_analytics(
    db: Session = Depends(get_db),
    date_from: Optional[date] = None,
    date_to: Optional[date] = None,
    limit: int = Query(10, ge=1, le=100),
):
    return analytics_service.get_vendor_analytics(
        db, date_from=date_from, date_to=date_to, limit=limit
    )


@router.get("/categories", response_model=List[CategoryAnalytics])
def category_analytics(
    db: Session = Depends(get_db),
    date_from: Optional[date] = None,
    date_to: Optional[date] = None,
):
    return analytics_service.get_category_analytics(db, date_from=date_from, date_to=date_to)


@router.get("/vat-summary", response_model=VATSummary)
def vat_summary(
    db: Session = Depends(get_db),
    date_from: Optional[date] = None,
    date_to: Optional[date] = None,
):
    return analytics_service.get_vat_summary(db, date_from=date_from, date_to=date_to)


@router.get("/payment-status", response_model=List[PaymentStatusAnalytics])
def payment_status(
    db: Session = Depends(get_db),
    date_from: Optional[date] = None,
    date_to: Optional[date] = None,
):
    return analytics_service.get_payment_status_analytics(db, date_from=date_from, date_to=date_to)


@router.get("/recent-invoices", response_model=List[RecentInvoice])
def recent_invoices(
    db: Session = Depends(get_db),
    limit: int = Query(10, ge=1, le=50),
):
    return analytics_service.get_recent_invoices(db, limit=limit)


from app.schemas.analytics import AgingReport, AnomalyAlert, ConcentrationRisk, ForecastResponse  # noqa: E402


@router.get("/forecast", response_model=ForecastResponse)
def cash_flow_forecast(
    db: Session = Depends(get_db),
    months: int = Query(3, ge=1, le=6, description="How many months to project forward"),
):
    """Linear regression on monthly spend → forward cash-flow projection with 80% prediction interval."""
    return analytics_service.get_forecast(db, forecast_months=months)


@router.get("/concentration-risk", response_model=ConcentrationRisk)
def concentration_risk(
    db: Session = Depends(get_db),
    date_from: Optional[date] = None,
    date_to: Optional[date] = None,
):
    """Vendor concentration risk: CR3 ratio and Herfindahl-Hirschman Index."""
    return analytics_service.get_concentration_risk(db, date_from=date_from, date_to=date_to)


@router.get("/anomalies", response_model=List[AnomalyAlert])
def anomalies(
    db: Session = Depends(get_db),
    z_threshold: float = Query(2.0, ge=1.0, le=5.0, description="Z-score threshold (default 2σ)"),
    min_invoices: int = Query(2, ge=2, le=20, description="Min invoices per vendor to analyse"),
):
    """Detect statistically anomalous invoices per vendor using z-score analysis."""
    return analytics_service.get_anomalies(db, z_threshold=z_threshold, min_invoices=min_invoices)


@router.get("/aging", response_model=AgingReport)
def invoice_aging(db: Session = Depends(get_db)):
    """Invoice aging report — buckets unpaid/overdue invoices by days past due."""
    return analytics_service.get_invoice_aging(db)
