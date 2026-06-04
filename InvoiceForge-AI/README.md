# InvoiceForge AI — Capstone Project 3

**Multi-Modal Document Data Extraction: The "Invoice-to-JSON" Processor**

An agent-orchestrated pipeline that ingests PDF/image invoices, runs OCR, extracts
structured fields with an LLM, validates totals, auto-corrects mismatches, and
returns validated JSON — backed by Supabase Postgres and a React frontend.

---

## Architecture

```mermaid
flowchart TD
    User([User]) --> UI[React Frontend]
    UI -->|POST /invoices/upload| API[FastAPI /api/invoices]
    API --> Storage[(Local /uploads dir)]
    API --> Orchestrator{{LangGraph Orchestrator}}

    Orchestrator --> OCR[OCR Agent<br/>pdfplumber + Tesseract + LLM Vision]
    OCR --> Extract[Extraction Agent<br/>GPT-4o via LiteLLM]
    Extract --> Validate{Validation Agent<br/>line items == total?}
    Validate -- valid --> Formatter[JSON Formatter Agent]
    Validate -- invalid --> Correct[Correction Agent<br/>GPT-4o]
    Correct --> Validate
    Formatter --> DB[(Supabase Postgres)]
    Formatter --> Response[/JSON Response/]
    Response --> UI

    subgraph LLM_Layer [LiteLLM Proxy @ litellm.amzur.com]
        Extract
        Correct
        OCR
    end
```

### Workflow stages

| Stage | Agent | Tools |
| --- | --- | --- |
| OCR | `ocr_agent` | pdfplumber, pytesseract, GPT-4o vision fallback |
| Extraction | `extraction_agent` | GPT-4o + Pydantic structured output |
| Validation | `validation_agent` | Deterministic Python rules + confidence scoring |
| Correction | `correction_agent` | GPT-4o reflection prompt (loop, max 2 retries) |
| Formatter | `formatter_agent` | Pydantic → JSON |
| Storage | `storage` service | SQLAlchemy async → Supabase Postgres |

---

## Tech stack

- **Backend:** FastAPI, LangGraph, LangChain, SQLAlchemy 2.0 async, Alembic
- **LLM:** GPT-4o via Amzur LiteLLM Proxy (reused from AI_Forge)
- **OCR:** pdfplumber (text PDFs) → pytesseract (images) → GPT-4o vision (fallback)
- **DB:** Supabase Postgres (asyncpg)
- **Frontend:** React 19 + Vite + TypeScript + Tailwind + TanStack Query
- **Packaging:** Docker + docker-compose

---

## Project structure

```
InvoiceForge-AI/
├── backend/
│   ├── app/
│   │   ├── agents/        # ocr, extraction, validation, correction, formatter
│   │   ├── ai/            # llm client, prompt templates
│   │   ├── api/           # FastAPI routers
│   │   ├── core/          # config, logging
│   │   ├── db/            # session, base
│   │   ├── models/        # SQLAlchemy ORM
│   │   ├── schemas/       # Pydantic
│   │   ├── services/      # ocr, storage
│   │   ├── workflows/     # invoice_graph.py (LangGraph StateGraph)
│   │   └── main.py
│   ├── alembic/
│   ├── tests/
│   ├── Dockerfile
│   ├── pytest.ini
│   └── requirements.txt
├── frontend/
│   ├── src/
│   │   ├── pages/         # UploadPage, ResultsPage, ReviewPage
│   │   ├── api/           # axios/fetch client
│   │   └── components/
│   └── package.json
└── docker-compose.yml
```

---

## Local development

### 1. Backend

```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
Copy-Item .env.example .env.dev   # fill creds (see Reusing AI_Forge below)
alembic upgrade head
uvicorn app.main:app --reload --port 8001
```

Swagger UI: http://localhost:8001/docs

### 2. Frontend

```powershell
cd frontend
npm install
npm run dev
```

App: http://localhost:5174

### 3. Tesseract (OCR fallback)

Install Tesseract for Windows: https://github.com/UB-Mannheim/tesseract/wiki
Add `C:\Program Files\Tesseract-OCR` to PATH or set `TESSERACT_CMD` in `.env.dev`.

### 4. Docker

```powershell
docker compose up --build
```

---

## Reusing AI_Forge credentials

The same `LITELLM_PROXY_URL`, `LITELLM_API_KEY`, and `DATABASE_URL` (Supabase)
configured in [AI_Forge/src/backend/.env.dev](../../AI_Forge/src/backend/.env.dev)
are reused. Copy them into [backend/.env.dev](backend/.env.dev) — see
[backend/.env.example](backend/.env.example) for the full list.

---

## API endpoints

| Method | Path | Description |
| --- | --- | --- |
| POST | `/api/invoices/upload` | Upload PDF/image, returns `document_id` |
| GET | `/api/invoices/{id}` | Get status + extracted JSON |
| GET | `/api/invoices/{id}/logs` | Validation & correction history |
| POST | `/api/invoices/{id}/review` | Human override of flagged fields |
| GET | `/api/invoices` | List recent invoices |

---

## Demo flow (final presentation)

1. Open frontend → upload sample invoice (PDF or PNG).
2. Watch live status: `OCR → Extraction → Validation → (Correction loop) → Formatter`.
3. Results page displays structured JSON + confidence score per field.
4. Flagged fields appear in the Review page for human override.
5. Final JSON is persisted to Supabase (`extracted_data` table).

---

## Techniques demonstrated

- Multi-modal AI (PDF/image input)
- Prompt engineering with structured output (Pydantic schemas)
- Agentic orchestration via **LangGraph StateGraph**
- Conditional routing (validation → correction loop)
- Retry pattern with bounded iterations
- Per-field confidence scoring
- Human-in-the-loop review UI
