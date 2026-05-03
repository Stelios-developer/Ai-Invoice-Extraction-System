"""Analytics queries — KPIs, monthly expenses, vendor / category / VAT breakdowns.

All numbers come from PostgreSQL via SQLAlchemy. We use pandas-style logic only
where it improves clarity (e.g. month bucketing) but never to substitute for
proper SQL aggregations.
"""
from __future__ import annotations

from datetime import date
from typing import Iterable, List, Optional

from sqlalchemy import case, desc, func, select
from sqlalchemy.orm import Session

from app.models.invoice import Invoice
from app.models.vendor import Vendor
from app.schemas.analytics import (
    CategoryAnalytics,
    KPIResponse,
    MonthlyExpense,
    PaymentStatusAnalytics,
    RecentInvoice,
    VATSummary,
    VendorAnalytics,
)


def _apply_date_filters(stmt, date_from: Optional[date], date_to: Optional[date]):
    if date_from:
        stmt = stmt.where(Invoice.invoice_date >= date_from)
    if date_to:
        stmt = stmt.where(Invoice.invoice_date <= date_to)
    return stmt


# --- KPIs ----------------------------------------------------------------

def get_kpis(db: Session, *, date_from: Optional[date] = None, date_to: Optional[date] = None) -> KPIResponse:
    base = select(Invoice)
    base = _apply_date_filters(base, date_from, date_to)

    total_expenses = db.execute(
        _apply_date_filters(select(func.coalesce(func.sum(Invoice.total_amount), 0.0)), date_from, date_to)
    ).scalar_one()
    total_vat = db.execute(
        _apply_date_filters(select(func.coalesce(func.sum(Invoice.vat_amount), 0.0)), date_from, date_to)
    ).scalar_one()
    count = db.execute(
        _apply_date_filters(select(func.count(Invoice.id)), date_from, date_to)
    ).scalar_one()

    avg = float(total_expenses) / count if count else 0.0
    largest = db.execute(
        _apply_date_filters(select(func.max(Invoice.total_amount)), date_from, date_to)
    ).scalar()

    paid = db.execute(
        _apply_date_filters(
            select(func.coalesce(func.sum(case((Invoice.payment_status == "paid", Invoice.total_amount), else_=0.0)), 0.0)),
            date_from, date_to,
        )
    ).scalar_one()
    unpaid = db.execute(
        _apply_date_filters(
            select(func.coalesce(func.sum(case((Invoice.payment_status == "unpaid", Invoice.total_amount), else_=0.0)), 0.0)),
            date_from, date_to,
        )
    ).scalar_one()
    overdue = db.execute(
        _apply_date_filters(
            select(func.coalesce(func.sum(case((Invoice.payment_status == "overdue", Invoice.total_amount), else_=0.0)), 0.0)),
            date_from, date_to,
        )
    ).scalar_one()

    top_vendor_row = db.execute(
        _apply_date_filters(
            select(Vendor.name, func.sum(Invoice.total_amount).label("t"))
            .join(Vendor, Vendor.id == Invoice.vendor_id)
            .group_by(Vendor.name)
            .order_by(desc("t"))
            .limit(1),
            date_from, date_to,
        )
    ).first()

    # MoM velocity — compare last two calendar months in the dataset
    all_month_rows = db.execute(
        select(Invoice.invoice_date, Invoice.total_amount)
        .where(Invoice.invoice_date.is_not(None), Invoice.total_amount.is_not(None))
        .order_by(Invoice.invoice_date)
    ).all()
    month_buckets: dict[str, float] = {}
    for inv_date, total in all_month_rows:
        key = inv_date.strftime("%Y-%m")
        month_buckets[key] = month_buckets.get(key, 0.0) + float(total or 0)
    mom_change_pct: Optional[float] = None
    current_month_total: Optional[float] = None
    prev_month_total: Optional[float] = None
    if len(month_buckets) >= 2:
        sorted_months = sorted(month_buckets.keys())
        current_month_total = round(month_buckets[sorted_months[-1]], 2)
        prev_month_total = round(month_buckets[sorted_months[-2]], 2)
        if prev_month_total and prev_month_total != 0:
            mom_change_pct = round((current_month_total - prev_month_total) / prev_month_total * 100, 1)

    return KPIResponse(
        total_expenses=round(float(total_expenses), 2),
        total_vat=round(float(total_vat), 2),
        number_of_invoices=int(count),
        average_invoice_amount=round(avg, 2),
        paid_amount=round(float(paid), 2),
        unpaid_amount=round(float(unpaid), 2),
        overdue_amount=round(float(overdue), 2),
        top_vendor=top_vendor_row[0] if top_vendor_row else None,
        largest_invoice=round(float(largest), 2) if largest is not None else None,
        current_month_total=current_month_total,
        prev_month_total=prev_month_total,
        mom_change_pct=mom_change_pct,
    )


# --- Monthly --------------------------------------------------------------

def _month_label(d: Optional[date]) -> Optional[str]:
    return d.strftime("%Y-%m") if d else None


def get_monthly_expenses(
    db: Session, *, date_from: Optional[date] = None, date_to: Optional[date] = None
) -> List[MonthlyExpense]:
    stmt = select(
        Invoice.invoice_date,
        Invoice.total_amount,
        Invoice.vat_amount,
    )
    stmt = _apply_date_filters(stmt, date_from, date_to)
    stmt = stmt.where(Invoice.invoice_date.is_not(None))

    buckets: dict[str, dict] = {}
    for inv_date, total, vat in db.execute(stmt).all():
        key = _month_label(inv_date)
        if key is None:
            continue
        b = buckets.setdefault(key, {"total": 0.0, "vat": 0.0, "count": 0})
        b["total"] += float(total or 0)
        b["vat"] += float(vat or 0)
        b["count"] += 1

    return [
        MonthlyExpense(
            month=k, total=round(v["total"], 2),
            vat=round(v["vat"], 2), invoice_count=v["count"],
        )
        for k, v in sorted(buckets.items())
    ]


# --- Vendor / Category / Payment status ---------------------------------

def get_vendor_analytics(
    db: Session, *, date_from: Optional[date] = None, date_to: Optional[date] = None,
    limit: Optional[int] = None,
) -> List[VendorAnalytics]:
    stmt = (
        select(
            Vendor.id, Vendor.name,
            func.coalesce(func.sum(Invoice.total_amount), 0.0).label("total_spent"),
            func.count(Invoice.id).label("invoice_count"),
        )
        .join(Invoice, Invoice.vendor_id == Vendor.id)
        .group_by(Vendor.id, Vendor.name)
        .order_by(desc("total_spent"))
    )
    stmt = _apply_date_filters(stmt, date_from, date_to)
    if limit:
        stmt = stmt.limit(limit)

    out: List[VendorAnalytics] = []
    for row in db.execute(stmt).all():
        total = float(row.total_spent or 0)
        cnt = int(row.invoice_count or 0)
        out.append(VendorAnalytics(
            vendor_id=row.id,
            vendor_name=row.name,
            total_spent=round(total, 2),
            invoice_count=cnt,
            average_invoice_amount=round(total / cnt, 2) if cnt else 0.0,
        ))
    return out


def get_category_analytics(
    db: Session, *, date_from: Optional[date] = None, date_to: Optional[date] = None,
) -> List[CategoryAnalytics]:
    stmt = (
        select(
            func.coalesce(Invoice.category, "Other").label("category"),
            func.coalesce(func.sum(Invoice.total_amount), 0.0).label("total"),
            func.count(Invoice.id).label("count"),
        )
        .group_by(Invoice.category)
        .order_by(desc("total"))
    )
    stmt = _apply_date_filters(stmt, date_from, date_to)
    return [
        CategoryAnalytics(
            category=row.category, total=round(float(row.total), 2),
            invoice_count=int(row.count),
        )
        for row in db.execute(stmt).all()
    ]


def get_payment_status_analytics(
    db: Session, *, date_from: Optional[date] = None, date_to: Optional[date] = None,
) -> List[PaymentStatusAnalytics]:
    stmt = (
        select(
            Invoice.payment_status,
            func.count(Invoice.id).label("count"),
            func.coalesce(func.sum(Invoice.total_amount), 0.0).label("total"),
        )
        .group_by(Invoice.payment_status)
    )
    stmt = _apply_date_filters(stmt, date_from, date_to)
    return [
        PaymentStatusAnalytics(
            status=row.payment_status, count=int(row.count),
            total=round(float(row.total), 2),
        )
        for row in db.execute(stmt).all()
    ]


def get_vat_summary(
    db: Session, *, date_from: Optional[date] = None, date_to: Optional[date] = None,
) -> VATSummary:
    base = _apply_date_filters(
        select(
            func.coalesce(func.sum(Invoice.vat_amount), 0.0),
            func.coalesce(func.sum(Invoice.subtotal_amount), 0.0),
            func.coalesce(func.sum(Invoice.total_amount), 0.0),
        ),
        date_from, date_to,
    )
    vat, subtotal, total = db.execute(base).one()
    return VATSummary(
        total_vat=round(float(vat), 2),
        total_subtotal=round(float(subtotal), 2),
        total_with_vat=round(float(total), 2),
        by_rate=[],  # Computed at line-item level — left empty for brevity in MVP.
    )


def get_recent_invoices(db: Session, limit: int = 10) -> List[RecentInvoice]:
    rows = db.execute(
        select(Invoice).join(Vendor)
        .order_by(desc(Invoice.created_at))
        .limit(limit)
    ).scalars().all()
    return [
        RecentInvoice(
            id=inv.id,
            invoice_number=inv.invoice_number,
            vendor_name=inv.vendor.name if inv.vendor else "",
            invoice_date=inv.invoice_date.isoformat() if inv.invoice_date else None,
            total_amount=round(float(inv.total_amount or 0), 2),
            payment_status=inv.payment_status,
        )
        for inv in rows
    ]


# --- Anomaly Detection -------------------------------------------------------

import math


def get_anomalies(
    db: Session,
    *,
    z_threshold: float = 2.0,
    min_invoices: int = 2,
) -> "List[AnomalyAlert]":
    """Flag invoices whose total deviates significantly from their vendor's mean.

    Algorithm:
      1. For each vendor compute mean and population stddev via SQL.
      2. Load invoices per vendor.
      3. Compute z-score per invoice: z = (x - mean) / stddev.
      4. Flag if z >= z_threshold (default 2σ) and vendor has >= min_invoices.
      5. Assign severity: warning = 2σ–3σ, critical = >3σ or >200% above mean.

    Only vendors with >= `min_invoices` are analysed (no statistical basis otherwise).
    """
    from app.schemas.analytics import AnomalyAlert

    # Pull vendor-level stats in one query
    stats_rows = db.execute(
        select(
            Invoice.vendor_id,
            func.avg(Invoice.total_amount).label("mean"),
            func.count(Invoice.id).label("cnt"),
        )
        .where(Invoice.total_amount.is_not(None))
        .group_by(Invoice.vendor_id)
        .having(func.count(Invoice.id) >= min_invoices)
    ).all()

    if not stats_rows:
        return []

    vendor_ids = [r.vendor_id for r in stats_rows]
    stats_map = {r.vendor_id: {"mean": float(r.mean), "cnt": int(r.cnt)} for r in stats_rows}

    # Compute stddev per vendor
    for vid, s in stats_map.items():
        sq_diff = db.execute(
            select(func.avg(
                (Invoice.total_amount - s["mean"]) * (Invoice.total_amount - s["mean"])
            ))
            .where(Invoice.vendor_id == vid, Invoice.total_amount.is_not(None))
        ).scalar_one()
        s["stddev"] = math.sqrt(float(sq_diff)) if sq_diff and sq_diff > 0 else 0.0

    # Fetch all invoices for these vendors with vendor name
    rows = db.execute(
        select(Invoice, Vendor.name.label("vendor_name"))
        .join(Vendor, Vendor.id == Invoice.vendor_id)
        .where(Invoice.vendor_id.in_(vendor_ids), Invoice.total_amount.is_not(None))
    ).all()

    alerts: "List[AnomalyAlert]" = []
    for inv, vendor_name in rows:
        s = stats_map.get(inv.vendor_id)
        if not s:
            continue
        mean, stddev = s["mean"], s["stddev"]
        if stddev == 0:
            continue
        amount = float(inv.total_amount)
        z = (amount - mean) / stddev
        if z < z_threshold:
            continue

        dev_pct = round((amount - mean) / mean * 100, 1)
        if z >= 3.0 or dev_pct >= 200.0:
            severity = "critical"
        else:
            severity = "warning"

        reason = (
            f"{vendor_name}'s average is "
            f"€{mean:,.2f}. This invoice is {dev_pct:+.1f}% above mean "
            f"(z={z:.1f}σ)."
        )

        alerts.append(AnomalyAlert(
            invoice_id=inv.id,
            invoice_number=inv.invoice_number or "—",
            vendor_id=inv.vendor_id,
            vendor_name=vendor_name,
            invoice_date=inv.invoice_date.isoformat() if inv.invoice_date else None,
            amount=round(amount, 2),
            vendor_mean=round(mean, 2),
            vendor_stddev=round(stddev, 2),
            z_score=round(z, 2),
            deviation_pct=dev_pct,
            severity=severity,
            reason=reason,
        ))

    alerts.sort(key=lambda a: a.z_score, reverse=True)
    return alerts


# --- Cash-Flow Forecasting ---------------------------------------------------

try:
    import numpy as np
    _NUMPY_AVAILABLE = True
except ImportError:  # pragma: no cover
    np = None  # type: ignore[assignment]
    _NUMPY_AVAILABLE = False


def get_forecast(
    db: Session,
    *,
    forecast_months: int = 3,
) -> "ForecastResponse":
    """Linear regression on monthly totals → forward projection.

    Algorithm:
      1. Fetch all (invoice_date, total_amount) rows ordered chronologically.
      2. Bucket into calendar months.
      3. Fit y = a·x + b  where x = integer month index (0, 1, 2, …).
      4. Compute residual std-dev for 80% prediction interval (±1.28σ).
      5. Project `forecast_months` into the future.
      6. Return R² and trend label so the caller can assess model quality.

    Requires ≥ 3 historical months. Returns empty list otherwise.
    """
    import math
    from app.schemas.analytics import ForecastPoint, ForecastResponse

    rows = db.execute(
        select(Invoice.invoice_date, Invoice.total_amount)
        .where(Invoice.invoice_date.is_not(None), Invoice.total_amount.is_not(None))
        .order_by(Invoice.invoice_date)
    ).all()

    # Bucket into months
    buckets: dict[str, float] = {}
    for inv_date, total in rows:
        key = inv_date.strftime("%Y-%m")
        buckets[key] = buckets.get(key, 0.0) + float(total)

    months_sorted = sorted(buckets.keys())
    if len(months_sorted) < 3:
        return ForecastResponse(points=[], slope_per_month=0.0, r_squared=0.0, trend="stable")

    if not _NUMPY_AVAILABLE:  # pragma: no cover
        # Graceful fallback: return historical only with no projection
        points = [
            ForecastPoint(month=m, total=round(buckets[m], 2), is_forecast=False,
                          lower_bound=round(buckets[m], 2), upper_bound=round(buckets[m], 2))
            for m in months_sorted
        ]
        return ForecastResponse(points=points, slope_per_month=0.0, r_squared=0.0, trend="stable")

    x = np.arange(len(months_sorted), dtype=float)
    y = np.array([buckets[m] for m in months_sorted])

    # Linear regression via least-squares
    coeffs = np.polyfit(x, y, 1)
    slope, intercept = float(coeffs[0]), float(coeffs[1])
    poly = np.poly1d(coeffs)

    # R²
    ss_res = float(np.sum((y - poly(x)) ** 2))
    ss_tot = float(np.sum((y - np.mean(y)) ** 2))
    r2 = round(1 - ss_res / ss_tot, 3) if ss_tot > 0 else 0.0

    # Prediction interval: 80% ≈ ±1.28σ of residuals
    residuals = y - poly(x)
    sigma = float(np.std(residuals, ddof=1)) if len(residuals) > 1 else 0.0
    z80 = 1.282

    # Historical points
    points: list = [
        ForecastPoint(
            month=m,
            total=round(buckets[m], 2),
            is_forecast=False,
            lower_bound=round(buckets[m], 2),
            upper_bound=round(buckets[m], 2),
        )
        for m in months_sorted
    ]

    # Future points
    last_month = months_sorted[-1]
    year, mon = int(last_month[:4]), int(last_month[5:])
    for i in range(1, forecast_months + 1):
        mon += 1
        if mon > 12:
            mon = 1; year += 1
        future_label = f"{year:04d}-{mon:02d}"
        xi = len(months_sorted) - 1 + i
        projected = float(poly(xi))
        points.append(ForecastPoint(
            month=future_label,
            total=round(max(0.0, projected), 2),
            is_forecast=True,
            lower_bound=round(max(0.0, projected - z80 * sigma), 2),
            upper_bound=round(max(0.0, projected + z80 * sigma), 2),
        ))

    # Trend label: slope relative to mean
    mean_monthly = float(np.mean(y))
    slope_pct = slope / mean_monthly if mean_monthly else 0.0
    if slope_pct > 0.05:
        trend = "growing"
    elif slope_pct < -0.05:
        trend = "declining"
    else:
        trend = "stable"

    return ForecastResponse(
        points=points,
        slope_per_month=round(slope, 2),
        r_squared=r2,
        trend=trend,
    )


# --- Vendor Concentration Risk -----------------------------------------------

def get_concentration_risk(
    db: Session,
    *,
    date_from: Optional[date] = None,
    date_to: Optional[date] = None,
) -> "ConcentrationRisk":
    """CR3 + Herfindahl-Hirschman Index for vendor spend concentration.

    CR3 = spend of top-3 vendors / total spend
    HHI = Σ (vendor_share_pct)²  (0–10,000 scale)

    Risk levels (CR3-based):
      low      < 0.40  — diversified supply base
      medium   0.40–0.60
      high     0.60–0.80  — meaningful concentration
      critical > 0.80  — single-source risk
    """
    from app.schemas.analytics import ConcentrationRisk

    stmt = (
        select(
            Vendor.name,
            func.coalesce(func.sum(Invoice.total_amount), 0.0).label("vendor_total"),
        )
        .join(Invoice, Invoice.vendor_id == Vendor.id)
        .group_by(Vendor.id, Vendor.name)
        .order_by(desc("vendor_total"))
    )
    if date_from:
        stmt = stmt.where(Invoice.invoice_date >= date_from)
    if date_to:
        stmt = stmt.where(Invoice.invoice_date <= date_to)

    rows = db.execute(stmt).all()
    if not rows:
        return ConcentrationRisk(
            top3_vendors=[], top3_spend=0.0, total_spend=0.0,
            concentration_ratio=0.0, hhi=0.0, risk_level="low",
            risk_label="No invoice data available.",
        )

    all_totals = [(r.name, float(r.vendor_total)) for r in rows]
    total_spend = sum(t for _, t in all_totals)
    if total_spend == 0:
        return ConcentrationRisk(
            top3_vendors=[], top3_spend=0.0, total_spend=0.0,
            concentration_ratio=0.0, hhi=0.0, risk_level="low",
            risk_label="No spend data available.",
        )

    top3 = all_totals[:3]
    top3_spend = sum(t for _, t in top3)
    cr3 = top3_spend / total_spend

    # HHI on 0–10,000 scale
    hhi = sum((t / total_spend * 100) ** 2 for _, t in all_totals)

    if cr3 >= 0.80:
        risk_level = "critical"
        risk_label = f"{cr3*100:.0f}% of spend is with 3 vendors — critical single-source exposure."
    elif cr3 >= 0.60:
        risk_level = "high"
        risk_label = f"{cr3*100:.0f}% of spend concentrated in top 3 vendors — high risk."
    elif cr3 >= 0.40:
        risk_level = "medium"
        risk_label = f"{cr3*100:.0f}% concentration — moderate vendor dependency."
    else:
        risk_level = "low"
        risk_label = f"Well-diversified at {cr3*100:.0f}% top-3 concentration."

    return ConcentrationRisk(
        top3_vendors=[n for n, _ in top3],
        top3_spend=round(top3_spend, 2),
        total_spend=round(total_spend, 2),
        concentration_ratio=round(cr3, 4),
        hhi=round(hhi, 1),
        risk_level=risk_level,
        risk_label=risk_label,
    )


# --- Invoice Aging Report -----------------------------------------------

def get_invoice_aging(db: Session) -> "AgingReport":
    """Bucket unpaid/overdue invoices by how many days past due they are.

    Buckets:
      Current   0-30 days
      Late     31-60 days
      Very Late 61-90 days
      Critical  91+ days

    Days are computed from due_date to today.  If due_date is missing we fall
    back to invoice_date + 30 days as a reasonable proxy.
    """
    import datetime as _dt
    from datetime import date as _date
    from app.schemas.analytics import AgingBucket, AgingReport

    today = _date.today()

    rows = db.execute(
        select(Invoice, Vendor.name.label("vendor_name"))
        .join(Vendor, Vendor.id == Invoice.vendor_id)
        .where(Invoice.payment_status.in_(["unpaid", "overdue"]))
        .where(Invoice.total_amount.is_not(None))
    ).all()

    BUCKETS = [
        ("Current (0-30d)",    0,  30),
        ("Late (31-60d)",     31,  60),
        ("Very Late (61-90d)", 61, 90),
        ("Critical (90d+)",   91, None),
    ]
    bucket_data: list[dict] = [
        {"label": b[0], "days_min": b[1], "days_max": b[2], "count": 0, "total": 0.0}
        for b in BUCKETS
    ]

    total_outstanding = 0.0
    most_overdue_vendor: Optional[str] = None
    most_overdue_days = -1
    most_overdue_amount: Optional[float] = None

    for inv, vendor_name in rows:
        ref = inv.due_date
        if ref is None and inv.invoice_date is not None:
            ref = inv.invoice_date + _dt.timedelta(days=30)
        if ref is None:
            continue

        days_overdue = (today - ref).days
        if days_overdue < 0:
            days_overdue = 0

        amount = float(inv.total_amount)
        total_outstanding += amount

        for b in bucket_data:
            max_d = b["days_max"]
            if b["days_min"] <= days_overdue and (max_d is None or days_overdue <= max_d):
                b["count"] += 1
                b["total"] += amount
                break

        if days_overdue > most_overdue_days:
            most_overdue_days = days_overdue
            most_overdue_vendor = vendor_name
            most_overdue_amount = amount

    return AgingReport(
        buckets=[
            AgingBucket(
                label=b["label"],
                days_min=b["days_min"],
                days_max=b["days_max"],
                count=b["count"],
                total_amount=round(b["total"], 2),
            )
            for b in bucket_data
        ],
        total_outstanding=round(total_outstanding, 2),
        most_overdue_vendor=most_overdue_vendor,
        most_overdue_amount=round(most_overdue_amount, 2) if most_overdue_amount else None,
    )
