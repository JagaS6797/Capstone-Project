# InvoiceForge-AI — Backend Features

FastAPI service that ingests invoice documents, runs them through a self-correcting LangGraph pipeline, persists the results to Supabase Postgres, and exposes everything via a small REST API.

> For the system-wide diagram and external dependencies see [ARCHITECTURE.md](./ARCHITECTURE.md).

---

## 1. Feature Catalogue

| # | Feature | Module |
|---|---|---|
| F-01 | Multi-modal upload (PDF + images) | [`api/invoices.py`](../backend/app/api/invoices.py), [`services/storage.py`](../backend/app/services/storage.py) |
| F-02 | Asynchronous background processing | [`api/invoices.py`](../backend/app/api/invoices.py), [`services/pipeline.py`](../backend/app/services/pipeline.py) |
| F-03 | 4-strategy OCR with portable PDF fallback | [`services/ocr.py`](../backend/app/services/ocr.py) |
| F-04 | LLM extraction → canonical `InvoiceData` JSON | [`agents/extraction_agent.py`](../backend/app/agents/extraction_agent.py) |
| F-05 | Deterministic validation engine + confidence scoring | [`agents/validation_agent.py`](../backend/app/agents/validation_agent.py) |
| F-06 | Bounded self-correction loop (max 2 attempts) | [`agents/correction_agent.py`](../backend/app/agents/correction_agent.py), [`workflows/invoice_graph.py`](../backend/app/workflows/invoice_graph.py) |
| F-07 | LangGraph state-machine orchestration | [`workflows/invoice_graph.py`](../backend/app/workflows/invoice_graph.py), [`agents/state.py`](../backend/app/agents/state.py) |
| F-08 | Final schema normalisation (Pydantic) | [`agents/formatter_agent.py`](../backend/app/agents/formatter_agent.py), [`schemas/invoice.py`](../backend/app/schemas/invoice.py) |
| F-09 | Full audit trail (validations + corrections) | [`models/document.py`](../backend/app/models/document.py) |
| F-10 | Human-in-the-loop JSON override with audit fields | [`api/invoices.py`](../backend/app/api/invoices.py), migration [`0002_review_audit.py`](../backend/alembic/versions/0002_review_audit.py) |
| F-11 | Original-file streaming for in-browser preview | [`api/invoices.py`](../backend/app/api/invoices.py) |
| F-12 | Recent-invoices listing for dashboard | [`api/invoices.py`](../backend/app/api/invoices.py) |
| F-13 | Health probe | [`main.py`](../backend/app/main.py) |
| F-14 | CORS + env-driven settings | [`main.py`](../backend/app/main.py), [`core/config.py`](../backend/app/core/config.py) |
| F-15 | Async SQLAlchemy + Alembic migrations | [`db/session.py`](../backend/app/db/session.py), [`alembic/`](../backend/alembic) |
| F-16 | LiteLLM proxy integration (text + vision) | [`ai/llm.py`](../backend/app/ai/llm.py) |
| F-17 | Pytest coverage of validation rules & graph routing | [`tests/`](../backend/tests) |
| F-18 | Docker image with Tesseract + Poppler baked in | [`Dockerfile`](../backend/Dockerfile) |

---

## 2. Features in Detail

### F-01 · Multi-modal Upload
- Endpoint: `POST /api/invoices/upload` (`multipart/form-data`).
- Accepted MIME types: `application/pdf`, `image/png`, `image/jpeg`, `image/webp`, `image/tiff`.
- Hard cap: `MAX_UPLOAD_MB` (default **20 MB**).
- Files are renamed to `{uuid4}.{ext}` before being written to `UPLOAD_DIR` — defeats path traversal and filename collisions.
- Returns `{ document_id, status, filename }` immediately; the heavy work runs in the background.

### F-02 · Asynchronous Background Processing
- The upload endpoint enqueues `_run_pipeline_bg(document_id)` via FastAPI `BackgroundTasks`, which opens its own DB session and runs `process_document()`.
- The client never blocks on OCR/LLM latency; the frontend polls `GET /{id}` every 1.5 s to observe state transitions.

### F-03 · Multi-Strategy OCR
Function: `extract_text(path, mime) -> (text, strategy)`.
1. **`pdfplumber`** — extracts native PDF text layer; wins if ≥ 40 chars.
2. **`pytesseract` (PDF)** — rasterises pages and OCRs them.
3. **`pytesseract` (image)** — direct OCR for PNG/JPG/WebP/TIFF.
4. **GPT-4o Vision** — final fallback; base64-encodes up to 3 pages at 200 DPI and asks the model to transcribe.

**Portability fix:** `_rasterise_pdf()` first tries `pdf2image.convert_from_path` (needs Poppler), then falls back to `pypdfium2`. PDFs work on Windows **without** installing Poppler.

### F-04 · LLM Extraction
- `extraction_agent` injects OCR text into `EXTRACTION_USER_TEMPLATE` and calls `chat_llm` (GPT-4o, temperature 0).
- Robust JSON parsing handles ` ```json … ``` ` markdown fences.
- On parse failure the agent stores `error="json parse error: …"` and lets validation flag it.

### F-05 · Validation & Confidence Scoring
Pure-Python rules (no LLM):

| Rule | Check |
|---|---|
| `required:invoice_number` | non-empty |
| `required:invoice_date` | non-empty |
| `required:vendor_name` | non-empty |
| `required:total` | not null |
| `line_items_sum_matches_total` | `Σ line_items.amount + tax ≈ total` (±0.02) |
| `line_items_sum_matches_subtotal` | `Σ line_items.amount ≈ subtotal` (±0.02) — skipped if either missing |

Confidence formula:
```
base       = (# required fields present) / (# required fields)
penalty    = 0.15 × (# failed rules)
confidence = clamp(0.0, 1.0, base − penalty)
```

### F-06 · Self-Correction Loop
- `MAX_CORRECTION_ATTEMPTS` (default **2**) caps the loop.
- `correction_agent` receives the OCR text, current invalid JSON, and formatted error list, then asks GPT-4o for a fix.
- Each attempt is persisted as a `CorrectionLog` row capturing `before_json`, `after_json`, and `reason` — full reproducibility.
- Routing logic in [`workflows/invoice_graph.py`](../backend/app/workflows/invoice_graph.py): `validation → correction → validation` until valid or capped.

### F-07 · LangGraph Orchestration
- `StateGraph(InvoiceState)` with 5 nodes: `ocr → extraction → validation → {formatter | correction}`.
- `route_after_validation()` is a conditional edge that selects the next node based on `is_valid` and `correction_attempts`.
- State is a `TypedDict(total=False)` so each node only writes the keys it owns.

### F-08 · Schema Normalisation
- `formatter_agent` coerces the dict into the canonical `InvoiceData` Pydantic model.
- Dates are serialised to ISO 8601; floats are preserved; unknown fields are dropped silently to keep the API contract clean.
- If coercion fails the raw dict is persisted so the human reviewer can still inspect it.

### F-09 · Audit Trail
- Every validation outcome → row in `if_validation_logs`.
- Every correction attempt → row in `if_correction_logs` (with before/after + reason).
- All cascades are `ON DELETE` so removing a document cleans up its history.

### F-10 · Human-in-the-Loop Override
- Endpoint: `POST /api/invoices/{id}/review` with body `{ data, reason? }`.
- Replaces `ExtractedData.json_data`, sets `Document.status = "completed"`, persists `review_reason` and `reviewed_at = now(UTC)`.
- Historical AI logs are intentionally retained — they become the "what the AI saw" snapshot for compliance.

### F-11 · Original-File Streaming
- `GET /api/invoices/{id}/file` streams the original upload with `Content-Disposition: inline`.
- Enables `<img>` / `<iframe>` previews in the browser without separate static-file hosting.

### F-12 · Recent Invoices
- `GET /api/invoices` returns the most recent **50** documents (`ORDER BY uploaded_at DESC`).
- Joins `ExtractedData.confidence_score` for the dashboard's confidence bar.

### F-13 · Health Probe
- `GET /health` returns `{ "status": "ok", "app": <APP_NAME> }`. Suitable for k8s/Compose readiness probes.

### F-14 · Configuration
All settings centralised in `Settings` (Pydantic). Highlights:

| Var | Default | Purpose |
|---|---|---|
| `DATABASE_URL` | — | `postgresql+asyncpg://…` runtime URL |
| `ALEMBIC_DATABASE_URL` | — | sync URL for migrations |
| `LITELLM_PROXY_URL` / `LITELLM_API_KEY` | — | LLM gateway |
| `LLM_MODEL` / `VISION_MODEL` | `gpt-4o` | model overrides |
| `UPLOAD_DIR` | `./uploads` | disk path |
| `MAX_UPLOAD_MB` | `20` | size cap |
| `TESSERACT_CMD` | — | Windows binary path |
| `POPPLER_PATH` | — | optional; pypdfium2 fallback if unset |
| `MAX_CORRECTION_ATTEMPTS` | `2` | self-correction cap |
| `FRONTEND_URL` | `http://localhost:5174` | CORS origin |

### F-15 · Database Migrations
- Migrations under [`backend/alembic/versions/`](../backend/alembic/versions):
  - `0001_init` — creates the four `if_*` tables.
  - `0002_review_audit` — adds `review_reason: text` and `reviewed_at: timestamptz` to `if_documents`.
- Run with `alembic upgrade head`.

### F-16 · LiteLLM Integration
- `chat_llm` — LangChain `ChatOpenAI` (temperature 0, 60 s timeout, 2 retries).
- `vision_client` — raw `openai.AsyncOpenAI` (90 s timeout) for multimodal calls.
- Both honour `LITELLM_USER_ID` for per-user telemetry on the LiteLLM dashboard.

### F-17 · Tests
- [`tests/test_validation.py`](../backend/tests/test_validation.py) — happy path + mismatched totals + missing required fields.
- [`tests/test_graph.py`](../backend/tests/test_graph.py) — conditional routing in 3 states + `build_invoice_graph()` compiles.
- Run with `pytest -q` from `backend/`.

### F-18 · Container Image
- `python:3.11-slim` base.
- `apt install tesseract-ocr poppler-utils libpq-dev gcc`.
- Default command: `alembic upgrade head && uvicorn app.main:app --host 0.0.0.0 --port 8001` (set by `docker-compose.yml`).

---

## 3. REST API Reference

Base path: `/api/invoices`

| Method | Path | Body | Response | Description |
|---|---|---|---|---|
| `POST` | `/upload` | multipart `file` | `InvoiceUploadResponse` | Validate, persist, dispatch pipeline. |
| `GET` | `` | — | `list[InvoiceSummary]` | Last 50 docs for dashboard. |
| `GET` | `/{id}` | — | `InvoiceDetail` | Full record + logs. |
| `GET` | `/{id}/file` | — | `FileResponse` (inline) | Stream original document. |
| `POST` | `/{id}/review` | `ReviewOverride` | `InvoiceDetail` | HITL override; sets status `completed`. |
| `GET` | `/health` | — | `{status, app}` | Health probe (root, not under `/api/invoices`). |

### Schemas (Pydantic)

- **`InvoiceData`** — canonical extraction target: `invoice_number, invoice_date, due_date, vendor_*, customer_*, currency, subtotal, tax, total, line_items[LineItem], notes`.
- **`LineItem`** — `description, quantity, unit_price, amount`.
- **`InvoiceUploadResponse`** — `{ document_id, status, filename }`.
- **`InvoiceSummary`** — `{ id, filename, status, uploaded_at, confidence_score }`.
- **`InvoiceDetail`** — summary + `{ error, data, review_reason, reviewed_at, validations[], corrections[] }`.
- **`ReviewOverride`** — `{ data: dict, reason: str? }`.

---

## 4. Data Model (Postgres)

| Table | Columns | Purpose |
|---|---|---|
| `if_documents` | id (UUID PK), filename, path, mime_type, status, error, uploaded_at, **review_reason**, **reviewed_at** | Document master record + HITL audit. |
| `if_extracted_data` | id, document_id (FK), json_data (JSON), confidence_score, created_at | Latest canonical JSON per doc (1-to-1). |
| `if_validation_logs` | id, document_id (FK), rule, status, detail, created_at | One row per rule outcome. |
| `if_correction_logs` | id, document_id (FK), attempt, before_json, after_json, reason, created_at | One row per LLM correction attempt. |

All FKs use `ON DELETE CASCADE`.

---

## 5. Local Dev Cheatsheet

```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
Copy-Item .env.example .env.dev   # edit real values
alembic upgrade head
uvicorn app.main:app --reload --port 8001
pytest -q
```
