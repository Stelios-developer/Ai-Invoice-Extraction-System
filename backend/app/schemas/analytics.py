"""Analytics schemas."""
from __future__ import annotations

from typing import List, Optional

from pydantic import BaseModel, ConfigDict


class KPIResponse(BaseModel):
    total_expenses: float
    total_vat: float
    number_of_invoices: int
    average_invoice_amount: float
    paid_amount: float
    unpaid_amount: float
    overdue_amount: float
    top_vendor: Optional[str] = None
    largest_invoice: Optional[float] = None
    # MoM velocity
    current_month_total: Optional[float] = None
    prev_month_total: Optional[float] = None
    mom_change_pct: Optional[float] = None   # positive = growth, negative = decline


class MonthlyExpense(BaseModel):
    month: str  # YYYY-MM
    total: float
    vat: float
    invoice_count: int


class VendorAnalytics(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    vendor_id: int
    vendor_name: str
    total_spent: float
    invoice_count: int
    average_invoice_amount: float


class CategoryAnalytics(BaseModel):
    category: str
    total: float
    invoice_count: int


class PaymentStatusAnalytics(BaseModel):
    status: str
    count: int
    total: float


class VATSummary(BaseModel):
    total_vat: float
    total_subtotal: float
    total_with_vat: float
    by_rate: List[dict]


class RecentInvoice(BaseModel):
    id: int
    invoice_number: str
    vendor_name: str
    invoice_date: Optional[str]
    total_amount: float
    payment_status: str


class AnomalyAlert(BaseModel):
    invoice_id: int
    invoice_number: str
    vendor_id: int
    vendor_name: str
    invoice_date: Optional[str]
    amount: float
    vendor_mean: float
    vendor_stddev: float
    z_score: float
    deviation_pct: float          # e.g. 340.0 means 340% above mean
    severity: str                 # "warning" | "critical"
    reason: str


class ForecastPoint(BaseModel):
    month: str            # YYYY-MM
    total: float          # actual (historical) or None for future
    is_forecast: bool
    lower_bound: float    # 80% prediction interval
    upper_bound: float


class ForecastResponse(BaseModel):
    points: List[ForecastPoint]
    slope_per_month: float   # €/month trend
    r_squared: float         # goodness of fit
    trend: str               # "growing" | "declining" | "stable"


class ConcentrationRisk(BaseModel):
    top3_vendors: List[str]
    top3_spend: float
    total_spend: float
    concentration_ratio: float   # CR3: top3 / total (0-1)
    hhi: float                   # Herfindahl-Hirschman Index (0-10000)
    risk_level: str              # "low" | "medium" | "high" | "critical"
    risk_label: str              # human-readable explanation


class AgingBucket(BaseModel):
    label: str
    days_min: int
    days_max: Optional[int]   # None = open-ended (90+)
    count: int
    total_amount: float


class AgingReport(BaseModel):
    buckets: List[AgingBucket]
    total_outstanding: float    # sum of all unpaid/overdue
    most_overdue_vendor: Optional[str] = None
    most_overdue_amount: Optional[float] = None
