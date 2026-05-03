# Project Report — AI Invoice Data Extraction & Analytics System

## Business Problem

Finance and operations teams in SMEs manually key invoice data from PDF emails and scanned images into spreadsheets. This costs hours per week, introduces transcription errors, and produces no analytical visibility into spending patterns. The system addresses this by automating ingestion, extraction, normalization, storage and analysis.

## Technical Solution

A containerised full-stack web application where users upload invoices in any common format. The backend extracts structured fields, cleans and validates the data, persists it to PostgreSQL, and exposes analytics and AI-assisted querying through a REST API consumed by a React dashboard.

## Architecture

The backend is strictly layered. FastAPI route handlers are thin — they translate HTTP to/from service calls and nothing more. All business logic sits in the service layer. The data model lives in SQLAlchemy ORM models, and Pydantic v2 schemas serve as the explicit contract between layers.

The extraction architecture uses the Strategy pattern: `PDFExtractor`, `CSVExtractor`, and `ImageExtractor` all implement the same `BaseExtractor.extract() → ExtractionResult` interface. The dispatcher (`invoice_extractor.py`) selects the right strategy by file extension. Adding a new format requires only a new class — no changes to routes, services or models.

## Backend Design

FastAPI was chosen for automatic schema validation, OpenAPI docs generation, async support, and Python-native type hints. Routes are grouped under `/api/invoices`, `/api/vendors`, `/api/analytics`, `/api/ai`, and `/health`. All routes use `Depends(get_db)` for database session injection, which makes the dependency easily overridable in tests.

## Database Design

Four tables: `vendors`, `invoices`, `invoice_line_items`, and `extraction_logs`. The `invoices` table carries a composite unique constraint on `(invoice_number, vendor_id, invoice_date)` preventing duplicates at the database level as a backstop to application-level detection. Separate indexes on `payment_status`, `category`, and `invoice_date` keep analytics queries fast. `extraction_logs` records every attempt — including failures — providing an audit trail independent of successful invoice creation.

## Data Extraction Approach

Text PDFs are parsed with `pdfplumber` (PyMuPDF as fallback). Compiled regex patterns extract invoice number, dates, amounts and vendor hints. A confidence score is computed from how many key fields were captured. CSV imports use `pandas.read_csv` with header normalisation; rows are grouped by `invoice_number` to reconstruct multi-line-item invoices. Image extraction is architecturally complete but defers OCR to an optional runtime dependency.

## Data Cleaning Approach

`data_cleaning.py` is intentionally pure (no I/O) so every function is trivially unit-testable. Key operations: `clean_amount` handles EU/US decimal separators, currency symbols, and parenthetical negatives. `parse_date` walks 8 format strings plus ISO fallback. `normalize_vendor_name` strips common legal suffixes so "Microsoft Ltd" and "Microsoft Inc." map to the same vendor. `infer_missing_amounts` fills in any one of subtotal/vat/total when the other two are present. Validation returns a `ValidationResult` with explicit warnings and errors, not a boolean.

## Analytics Logic

All analytics run as SQL aggregations via SQLAlchemy, not in-application loops over result sets. Monthly bucketing is the one exception — it's done in Python after fetching date/amount tuples, which keeps it portable across PostgreSQL and SQLite. Every analytics endpoint accepts `date_from`/`date_to` filters injected via `WHERE` clauses rather than client-side filtering.

## AI Service Design

Two modes coexist transparently. Rule-based mode uses regex pattern matching to classify the intent of a question, then executes a pre-written parameterised SQL query. Results are returned as `AIAnswerResponse` with source invoice references. LLM mode (when `LLM_API_KEY` is set) runs the rule-based query first, then sends the answer as context to the LLM with an instruction to preserve all numbers exactly. This makes the LLM safe: it can never hallucinate amounts or query the database directly.

## Frontend Design

React 18 with TypeScript and Vite. State is local per-page using `useState`/`useEffect` — no global state library needed for this scope. The API client (`client.ts`) is the single source of truth for all HTTP calls; no component imports axios directly. Recharts renders all charts with a constrained editorial colour palette. The CSS uses design tokens (`var(--accent)`, `var(--border)`, etc.) for consistency without a CSS-in-JS library.

## Testing Strategy

Five test files cover different concerns: `test_health.py` (smoke), `test_data_cleaning.py` (unit, 24 parametrised cases), `test_invoice_extraction.py` (unit + integration with real ORM rows), `test_analytics.py` (integration with deterministic seed data), and `test_api_invoices.py` (end-to-end through the FastAPI TestClient). The `conftest.py` fixture creates an in-memory SQLite database and overrides the FastAPI `get_db` dependency, giving each test function full isolation via transaction rollback.

## Deployment Strategy

Docker Compose orchestrates four services: `postgres` (with health check), `backend` (waits for postgres healthy), `seed` (runs once after backend is healthy), and `frontend` (nginx serving the Vite build). The `Makefile` provides convenient shortcuts for local development, migrations, testing and database shells.

## Limitations

OCR for scanned images requires external binary installation. The application has no authentication layer. LLM responses are synchronous (no streaming). PDF regex extraction depends on text-layer invoices and may score low confidence on unusual layouts.

## Future Work

Tesseract/EasyOCR integration for scanned PDFs; JWT authentication with role-based access; Celery background queue for async extraction; S3-compatible file storage; pgvector semantic search over invoice text; export to Excel/PDF; multi-currency normalisation.

## Skills Demonstrated

Python · FastAPI · SQLAlchemy 2.x · Alembic · PostgreSQL · pandas · Pydantic v2 · REST API design · Strategy design pattern · Data cleaning and validation · SQL aggregations · React · TypeScript · Vite · Recharts · Docker · pytest · regex parsing · LLM integration architecture
