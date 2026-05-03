# API Contract

Base URL: `http://localhost:8000/api`

All error responses follow:
```json
{ "error": { "code": "string", "message": "string" } }
```

---

## Health

### `GET /health`
```json
{ "status": "ok", "service": "AI Invoice Extraction API", "version": "1.0.0" }
```

---

## Invoices

### `POST /api/invoices/upload`
**Body:** `multipart/form-data` with `file` field (PDF/PNG/JPG/JPEG/CSV, max 10 MB)

**PDF/Image response (201):** `InvoiceRead` — see schema below.

**CSV response (201):**
```json
{ "created_invoices": 3, "skipped_duplicates": 0, "errors": [], "invoice_ids": [1,2,3] }
```

**Errors:** `415 unsupported_file` · `413 file_too_large` · `409 duplicate_invoice` · `422 extraction_error`

---

### `GET /api/invoices`
| Param | Type | Default |
|---|---|---|
| page | int | 1 |
| page_size | int | 20 |
| search | string | — |
| vendor_id | int | — |
| payment_status | paid\|unpaid\|overdue\|pending | — |
| category | string | — |
| date_from | YYYY-MM-DD | — |
| date_to | YYYY-MM-DD | — |
| sort | invoice_date\|total_amount\|created_at | invoice_date |
| order | asc\|desc | desc |

**Response:**
```json
{
  "items": [ InvoiceListItem ],
  "pagination": { "page": 1, "page_size": 20, "total": 50, "total_pages": 3 }
}
```

---

### `GET /api/invoices/{id}` → `InvoiceRead`

### `PUT /api/invoices/{id}` → `InvoiceRead`
Body: any subset of `{ invoice_number, invoice_date, due_date, currency, subtotal_amount, vat_amount, total_amount, payment_status, category }`

### `DELETE /api/invoices/{id}` → 204

### `GET /api/invoices/{id}/raw-text`
```json
{ "invoice_id": 1, "raw_text": "..." }
```

### `GET /api/invoices/{id}/summary` → `InvoiceSummaryResponse`

---

## Vendors

### `GET /api/vendors` → `VendorWithStats[]`
### `GET /api/vendors/{id}` → `VendorRead`
### `GET /api/vendors/{id}/invoices` → `InvoiceListItem[]`

---

## Analytics

All analytics endpoints accept optional `date_from` and `date_to` (YYYY-MM-DD).

### `GET /api/analytics/kpis`
```json
{
  "total_expenses": 25420.50, "total_vat": 4872.00,
  "number_of_invoices": 32, "average_invoice_amount": 794.39,
  "paid_amount": 21200.00, "unpaid_amount": 2100.00, "overdue_amount": 1120.50,
  "top_vendor": "Microsoft", "largest_invoice": 2728.00
}
```

### `GET /api/analytics/monthly-expenses`
```json
[{ "month": "2024-01", "total": 3500.50, "vat": 670.20, "invoice_count": 12 }]
```

### `GET /api/analytics/vendors?limit=10`
```json
[{ "vendor_id": 1, "vendor_name": "Microsoft", "total_spent": 5200.00, "invoice_count": 8, "average_invoice_amount": 650.00 }]
```

### `GET /api/analytics/categories`
```json
[{ "category": "Software", "total": 4200.00, "invoice_count": 9 }]
```

### `GET /api/analytics/payment-status`
```json
[{ "status": "paid", "count": 20, "total": 13500.00 }]
```

### `GET /api/analytics/vat-summary`
```json
{ "total_vat": 4872.00, "total_subtotal": 20548.50, "total_with_vat": 25420.50, "by_rate": [] }
```

### `GET /api/analytics/recent-invoices?limit=10`

---

## AI

### `POST /api/ai/ask`
```json
// Request
{ "question": "How much did we spend on Microsoft in March 2024?" }

// Response
{
  "question": "...", "answer": "You spent €2,604.00 on Microsoft in March 2024.",
  "mode": "rule_based", "confidence": 0.92,
  "sources": [{ "invoice_id": 11, "invoice_number": "INV-2024-011" }]
}
```

### `POST /api/ai/summarize-invoice/{id}`
```json
{
  "invoice_id": 1, "summary": "Invoice INV-2024-001 from Microsoft...",
  "mode": "rule_based", "confidence": 0.8
}
```

---

## Schemas

### `InvoiceRead`
```json
{
  "id": 1, "invoice_number": "INV-2024-001",
  "vendor": { "id": 1, "name": "Microsoft", "tax_id": "EL123456789", ... },
  "invoice_date": "2024-01-12", "due_date": "2024-02-12",
  "currency": "EUR", "subtotal_amount": 1000.0, "vat_amount": 240.0, "total_amount": 1240.0,
  "payment_status": "paid", "category": "Software",
  "line_items": [{ "id": 1, "description": "M365", "quantity": 10, "unit_price": 8.0, "vat_rate": 24.0, "line_total": 80.0 }],
  "source_filename": "invoice_a1b2.pdf", "file_type": "pdf", "extraction_confidence": 0.86,
  "created_at": "2024-01-12T10:00:00", "updated_at": "2024-01-12T10:00:00"
}
```
