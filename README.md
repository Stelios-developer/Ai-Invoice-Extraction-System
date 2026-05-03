<p align="center">
  <img src="docs/banner.svg" alt="AI Invoice Extraction & Analytics System" width="100%"/>
</p>

<p align="center">
  <img src="https://img.shields.io/badge/Python-3.11+-3776AB?style=flat-square&logo=python&logoColor=white" alt="Python"/>
  <img src="https://img.shields.io/badge/FastAPI-0.110-009688?style=flat-square&logo=fastapi&logoColor=white" alt="FastAPI"/>
  <img src="https://img.shields.io/badge/React-18-61DAFB?style=flat-square&logo=react&logoColor=black" alt="React"/>
  <img src="https://img.shields.io/badge/TypeScript-5-3178C6?style=flat-square&logo=typescript&logoColor=white" alt="TypeScript"/>
  <img src="https://img.shields.io/badge/Claude_AI-Haiku-1A4A38?style=flat-square&logo=anthropic&logoColor=white" alt="Claude AI"/>
  <img src="https://img.shields.io/badge/Docker-Compose-2496ED?style=flat-square&logo=docker&logoColor=white" alt="Docker"/>
  <img src="https://img.shields.io/badge/SQLAlchemy-2.x-CC2927?style=flat-square&logo=databricks&logoColor=white" alt="SQLAlchemy"/>
  <img src="https://img.shields.io/badge/License-MIT-22C55E?style=flat-square" alt="License"/>
</p>

<p align="center">
  A full-stack portfolio project that <strong>extracts structured data from invoices</strong> (PDF, CSV, image) and delivers a rich analytics dashboard with AI-powered insights — powered by Claude Haiku.
</p>

---

## ✨ Screenshots

<details open>
<summary><strong>📊 Analytics Dashboard — KPIs, anomaly detection, vendor concentration, monthly spend</strong></summary>
<br>

![Analytics Dashboard](docs/screenshots/dashboard.png)

</details>

<details>
<summary><strong>📋 Invoice List — search, filter by status/category/date, paginated</strong></summary>
<br>

![Invoice List](docs/screenshots/invoice-detail.png)

</details>

<details>
<summary><strong>📤 Upload Invoice — drag-and-drop PDF, CSV, PNG/JPG</strong></summary>
<br>

![Upload Invoice](docs/screenshots/Upload%20Invoice.png)

</details>

<details>
<summary><strong>🤖 AI Assistant — powered by Claude Haiku</strong></summary>
<br>

![AI Assistant](docs/screenshots/ai-assistant.png)

</details>

---

## 🚀 Features

### 📤 Intelligent Data Extraction
| | |
|---|---|
| 📄 **Multi-format upload** | PDF, CSV, PNG/JPG — all handled automatically |
| 🔍 **Field extraction** | Vendor, dates, amounts, VAT, line items, tax ID |
| 📊 **Confidence scoring** | Per-field quality scores with visual breakdown |
| 🔄 **Duplicate detection** | Re-uploading the same invoice is a no-op |

### 📈 Analytics Dashboard
| | |
|---|---|
| 💳 **KPI cards** | Total spend, VAT, invoice count, MoM velocity |
| 📉 **MoM velocity** | % change vs previous month with trend arrow |
| 📆 **Monthly area chart** | Spend over time with interactive tooltips |
| 🍩 **Donut charts** | Payment status & spend by category |
| 📊 **Vendor bar chart** | Top vendors by total spend |
| 🔮 **Cash flow forecast** | Linear regression + 3-month projection (R² shown) |
| ⚠️ **Anomaly detection** | Z-score analysis, flags statistical outliers per vendor |
| 🏦 **Concentration risk** | CR3 ratio + Herfindahl-Hirschman Index (HHI) |
| 🗓️ **Invoice aging** | 0–30d / 31–60d / 61–90d / 90d+ buckets with visual strip |

### 📋 Invoice Management
| | |
|---|---|
| 🔎 **Search & filter** | By vendor, status, category, date range |
| ✏️ **Inline editing** | Payment status, dates, amounts, category |
| 📥 **Excel export** | Two-sheet XLSX with filters applied |
| 🗑️ **Delete invoice** | With confirmation guard |

### 🤖 AI Assistant (Claude)
| | |
|---|---|
| 💬 **Natural language Q&A** | *"What are my top 3 vendors this year?"* |
| ⚡ **Rule-based fallback** | Always available — no API key required |
| 🧠 **LLM mode** | Powered by Claude Haiku (Anthropic) or any OpenAI-compatible model |
| 📝 **Markdown responses** | Rich formatted answers with source invoice links |
| 📄 **Invoice summaries** | AI-generated 2–3 sentence executive summary per invoice |

### 🔭 Observability
- Prometheus-format metrics at `GET /metrics` (request counts, durations, confidence buckets)
- Structured JSON logging throughout

---

## 🛠️ Tech Stack

| Layer | Technology |
|---|---|
| **Backend** | Python 3.11+, FastAPI, SQLAlchemy 2.x, Alembic, Pydantic v2 |
| **Extraction** | pdfplumber, Pillow, pandas |
| **Analytics** | NumPy (forecasting + z-score), openpyxl (Excel export) |
| **AI** | httpx → Anthropic Messages API / OpenAI Chat Completions |
| **Database** | PostgreSQL (production) · SQLite (local dev, zero config) |
| **Frontend** | React 18, TypeScript, Vite, Recharts |
| **Infrastructure** | Docker Compose, nginx |

---

## ⚡ Quick Start

### Local (no Docker)

**1. Backend**
```bash
cd backend
pip install -r requirements.txt
cp .env.example .env          # USE_SQLITE=1 is set by default
python -m uvicorn app.main:app --reload
# → http://localhost:8000/docs
```

Seed with sample invoices:
```bash
python -m app.db.seed
```

**2. Frontend**
```bash
cd frontend
npm install
npm run dev
# → http://localhost:5173
```

### Docker (full stack)
```bash
docker compose up --build
# postgres + backend (8000) + seed + frontend via nginx (3000)
```

---

## 🤖 Enable Claude AI

Add to `backend/.env`:

```env
LLM_PROVIDER=anthropic
LLM_API_KEY=your-anthropic-api-key
LLM_MODEL=claude-haiku-4-5-20251001
LLM_BASE_URL=https://api.anthropic.com
```

Restart the backend. The AI Assistant automatically switches to LLM mode — no code changes needed.

> Works with any **OpenAI-compatible** endpoint too (set `LLM_PROVIDER=openai` and point `LLM_BASE_URL` at your provider).

---

## 📡 API Reference

| Method | Endpoint | Description |
|---|---|---|
| `POST` | `/api/invoices/upload` | Upload PDF / CSV / image |
| `GET` | `/api/invoices` | List with filters & pagination |
| `GET` | `/api/invoices/{id}` | Invoice detail |
| `PUT` | `/api/invoices/{id}` | Update invoice fields |
| `GET` | `/api/invoices/export` | Download filtered Excel |
| `GET` | `/api/analytics/kpis` | KPI summary (with MoM velocity) |
| `GET` | `/api/analytics/monthly-expenses` | Monthly spend totals |
| `GET` | `/api/analytics/forecast` | 3-month cash flow forecast |
| `GET` | `/api/analytics/anomalies` | Spend anomaly alerts |
| `GET` | `/api/analytics/concentration-risk` | Vendor CR3 + HHI |
| `GET` | `/api/analytics/aging` | Invoice aging buckets |
| `GET` | `/api/analytics/vendors` | Vendor breakdown |
| `GET` | `/api/analytics/categories` | Category breakdown |
| `POST` | `/api/ai/ask` | Natural language Q&A |
| `POST` | `/api/ai/summarize-invoice/{id}` | Per-invoice AI summary |
| `GET` | `/metrics` | Prometheus metrics |

Interactive docs available at `http://localhost:8000/docs` (Swagger UI).

---

## 🗂️ Project Structure

```
ai-invoice-extraction-system/
├── backend/
│   ├── app/
│   │   ├── api/routes/          # FastAPI routers (invoices, analytics, ai)
│   │   ├── core/                # Config, logging, Prometheus metrics, exceptions
│   │   ├── db/                  # Database setup & seed script
│   │   ├── models/              # SQLAlchemy ORM models
│   │   ├── schemas/             # Pydantic v2 request/response schemas
│   │   └── services/
│   │       ├── extractors/      # PDF, CSV, image extraction pipelines
│   │       ├── analytics_service.py   # KPIs, forecast, anomalies, aging
│   │       ├── ai_service.py          # Claude / OpenAI integration
│   │       └── invoice_service.py
│   ├── sample_data/             # Test PDFs & CSVs
│   ├── tests/
│   ├── .env.example
│   └── requirements.txt
├── frontend/
│   └── src/
│       ├── api/                 # Axios client with typed endpoints
│       ├── components/          # Shared UI (charts, cards, modals)
│       ├── pages/               # Dashboard, Invoices, AI Assistant, Detail
│       ├── types/               # TypeScript interfaces
│       └── utils/               # Formatters, constants
├── docs/
│   └── banner.svg
├── docker-compose.yml
└── README.md
```

---

## 📄 License

MIT © [Stelios](https://github.com/Stelios-developer)
