"""API-level tests using the FastAPI TestClient."""
from io import BytesIO


SAMPLE_CSV = b"""invoice_number,vendor_name,vendor_tax_id,invoice_date,due_date,currency,subtotal_amount,vat_amount,total_amount,payment_status,category,description,quantity,unit_price,vat_rate,line_total
INV-API-1,Microsoft,EL123456789,2024-01-12,2024-02-12,EUR,1000.00,240.00,1240.00,paid,Software,M365,10,8,24,80
INV-API-2,Adobe,IE9012345D,2024-02-03,2024-03-05,EUR,720.00,172.80,892.80,paid,Software,Creative Cloud,3,239.99,24,719.97
INV-API-3,Microsoft,EL123456789,2024-03-15,2024-04-15,EUR,1100.00,264.00,1364.00,unpaid,Software,M365,12,8,24,96
"""


def _upload_seed(client):
    files = {"file": ("seed.csv", BytesIO(SAMPLE_CSV), "text/csv")}
    r = client.post("/api/invoices/upload", files=files)
    assert r.status_code == 201, r.text
    return r.json()


def test_upload_csv_creates_invoices(client):
    body = _upload_seed(client)
    assert body["created_invoices"] == 3
    assert body["skipped_duplicates"] == 0


def test_list_invoices_pagination_and_filter(client):
    _upload_seed(client)

    r = client.get("/api/invoices?page=1&page_size=2")
    assert r.status_code == 200
    body = r.json()
    assert len(body["items"]) == 2
    assert body["pagination"]["total"] >= 3

    r = client.get("/api/invoices?payment_status=unpaid")
    assert r.status_code == 200
    body = r.json()
    assert all(i["payment_status"] == "unpaid" for i in body["items"])


def test_get_invoice_detail(client):
    _upload_seed(client)
    r = client.get("/api/invoices?page=1&page_size=1")
    invoice_id = r.json()["items"][0]["id"]

    r = client.get(f"/api/invoices/{invoice_id}")
    assert r.status_code == 200
    body = r.json()
    assert "vendor" in body and "line_items" in body
    assert body["vendor"]["name"]


def test_get_unknown_invoice_returns_404(client):
    r = client.get("/api/invoices/999999")
    assert r.status_code == 404
    assert r.json()["error"]["code"] == "not_found"


def test_kpis_endpoint(client):
    _upload_seed(client)
    r = client.get("/api/analytics/kpis")
    assert r.status_code == 200
    body = r.json()
    assert body["number_of_invoices"] >= 3
    assert body["total_expenses"] > 0
    assert body["top_vendor"] in ("Microsoft", "Adobe")


def test_ai_ask_rule_based(client):
    _upload_seed(client)
    r = client.post("/api/ai/ask", json={"question": "What are the top 5 vendors?"})
    assert r.status_code == 200
    body = r.json()
    assert body["mode"] == "rule_based"
    assert "vendors" in body["answer"].lower()


def test_unsupported_file_extension(client):
    files = {"file": ("malicious.exe", BytesIO(b"MZ\x00\x00"), "application/octet-stream")}
    r = client.post("/api/invoices/upload", files=files)
    assert r.status_code == 415
    assert r.json()["error"]["code"] == "unsupported_file"
