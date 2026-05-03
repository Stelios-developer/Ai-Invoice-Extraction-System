# Architecture Overview

## System Diagram

```
┌─────────────────────────────────────────────────────────────────┐
│                        Browser (React/Vite)                     │
│  Dashboard │ Invoices │ Upload │ Vendors │ AI Assistant         │
└───────────────────────────┬─────────────────────────────────────┘
                            │ HTTP (Axios)
                            ▼
┌─────────────────────────────────────────────────────────────────┐
│               FastAPI (Python 3.11)  :8000                      │
│                                                                 │
│  ┌────────────┐  ┌──────────────┐  ┌───────────┐  ┌────────┐  │
│  │  /invoices │  │  /analytics  │  │  /vendors │  │  /ai   │  │
│  └─────┬──────┘  └──────┬───────┘  └─────┬─────┘  └───┬────┘  │
│        │                │                │             │        │
│  ┌─────▼────────────────▼────────────────▼─────────────▼─────┐ │
│  │                   Service Layer                            │ │
│  │  InvoiceService │ AnalyticsService │ AIService             │ │
│  │  VendorService  │ DataCleaning     │ Extractors (Strategy) │ │
│  └───────────────────────────┬────────────────────────────────┘ │
│                              │                                  │
│  ┌───────────────────────────▼────────────────────────────────┐ │
│  │              SQLAlchemy ORM (Pydantic v2)                  │ │
│  └───────────────────────────┬────────────────────────────────┘ │
└──────────────────────────────┼──────────────────────────────────┘
                               │
                    ┌──────────▼──────────┐
                    │  PostgreSQL :5432    │
                    │  vendors            │
                    │  invoices           │
                    │  invoice_line_items │
                    │  extraction_logs    │
                    └─────────────────────┘
```

## Extractor Strategy Pattern

```
FileUpload ──► InvoiceExtractor (dispatcher)
                    │
          ┌─────────┼──────────┐
          ▼         ▼          ▼
      PDFExtractor  CSVExtractor  ImageExtractor
      (pdfplumber)  (pandas)      (PIL + OCR hook)
          │         │          │
          └────┬────┘          │
               ▼               ▼
          ExtractionResult  ExtractionResult (partial / no OCR)
               │
          DataCleaning ──► Validation ──► DuplicateDetection
               │
          VendorService (get_or_create)
               │
          InvoiceService (persist)
               │
          PostgreSQL
```

## AI Service Flow

```
Question ──► AIService.answer_question()
                    │
           LLM_API_KEY set?
           /               \
          No               Yes
          │                 │
   rule_based_answer()   rule_based_answer()
   (SQL + pattern match)     │
          │              pre-fetch context
          │                  │
          │             _llm_chat(context)
          │                  │
          │             LLM rewrites (no SQL access)
          └───────┬──────────┘
                  ▼
           AIAnswerResponse { question, answer, mode, confidence, sources }
```

## Data Flow

```
1. User uploads file via POST /api/invoices/upload
2. validate_extension() + validate_size()
3. save_upload_bytes() → uploads/safe_name_xxxx.pdf
4. get_extractor_for(filename) → PDFExtractor | CSVExtractor | ImageExtractor
5. extractor.extract(path) → ExtractionResult { invoices: [raw_dict] }
6. clean_extracted_invoice(raw) → normalized dict
7. validate_invoice(cleaned) → ValidationResult
8. find_duplicate_invoice(db, ...) → None | Invoice
9. get_or_create_vendor(db, ...) → Vendor
10. Invoice + InvoiceLineItem rows persisted
11. ExtractionLog row persisted
12. InvoiceRead schema serialized → JSON response
13. Frontend updates dashboard
```
