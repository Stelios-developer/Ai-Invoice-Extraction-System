"""Analytics aggregation tests."""
from datetime import date

from app.models.invoice import Invoice
from app.models.vendor import Vendor
from app.services import analytics_service


def _seed(db):
    v_ms = Vendor(name="Microsoft", normalized_name="microsoft")
    v_aws = Vendor(name="Amazon Web Services", normalized_name="amazon web services")
    db.add_all([v_ms, v_aws])
    db.flush()

    db.add_all([
        Invoice(invoice_number="A-1", vendor_id=v_ms.id, invoice_date=date(2024, 1, 10),
                total_amount=1000.0, vat_amount=240.0, subtotal_amount=760.0,
                payment_status="paid", category="Software", currency="EUR"),
        Invoice(invoice_number="A-2", vendor_id=v_ms.id, invoice_date=date(2024, 2, 5),
                total_amount=500.0, vat_amount=96.0, subtotal_amount=404.0,
                payment_status="unpaid", category="Software", currency="EUR"),
        Invoice(invoice_number="A-3", vendor_id=v_aws.id, invoice_date=date(2024, 1, 22),
                total_amount=800.0, vat_amount=153.6, subtotal_amount=646.4,
                payment_status="paid", category="Cloud", currency="USD"),
        Invoice(invoice_number="A-4", vendor_id=v_aws.id, invoice_date=date(2024, 2, 15),
                total_amount=400.0, vat_amount=76.8, subtotal_amount=323.2,
                payment_status="overdue", category="Cloud", currency="USD"),
    ])
    db.flush()


def test_kpis(db_session):
    _seed(db_session)
    kpis = analytics_service.get_kpis(db_session)
    assert kpis.number_of_invoices == 4
    assert kpis.total_expenses == 2700.0
    assert kpis.paid_amount == 1800.0
    assert kpis.unpaid_amount == 500.0
    assert kpis.overdue_amount == 400.0
    assert kpis.top_vendor == "Microsoft"
    assert kpis.largest_invoice == 1000.0


def test_monthly_expenses(db_session):
    _seed(db_session)
    monthly = analytics_service.get_monthly_expenses(db_session)
    months = {m.month for m in monthly}
    assert months == {"2024-01", "2024-02"}
    jan = next(m for m in monthly if m.month == "2024-01")
    assert jan.total == 1800.0
    assert jan.invoice_count == 2


def test_vendor_analytics(db_session):
    _seed(db_session)
    vendors = analytics_service.get_vendor_analytics(db_session)
    assert len(vendors) == 2
    assert vendors[0].vendor_name == "Microsoft"
    assert vendors[0].invoice_count == 2
    assert vendors[0].total_spent == 1500.0
    assert vendors[0].average_invoice_amount == 750.0


def test_category_analytics(db_session):
    _seed(db_session)
    cats = analytics_service.get_category_analytics(db_session)
    assert len(cats) == 2
    by_name = {c.category: c for c in cats}
    assert by_name["Software"].total == 1500.0
    assert by_name["Cloud"].invoice_count == 2


def test_payment_status_analytics(db_session):
    _seed(db_session)
    rows = analytics_service.get_payment_status_analytics(db_session)
    by_status = {r.status: r for r in rows}
    assert by_status["paid"].count == 2
    assert by_status["unpaid"].count == 1
    assert by_status["overdue"].count == 1
