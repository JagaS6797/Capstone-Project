# InvoiceForge-AI — Architecture

> Multi-modal, agent-orchestrated **Invoice → JSON** processor.
> FastAPI + LangGraph + LiteLLM (GPT-4o) + Supabase Postgres + React 19.

---

## 1. System overview (C4 — Container level)

```mermaid
flowchart LR
    User([User / Reviewer])

    subgraph Browser
      UI[React 19 + Vite SPA<br/>localhost:5174]
    end

    subgraph Server[FastAPI Backend localhost:8001]
      API[REST API<br/>/api/invoices]
      PIPE[Pipeline Service<br/>BackgroundTasks]
      GRAPH{{LangGraph<br/>StateGraph}}
      OCRSVC[OCR Service<br/>fallback chain]
      STOR[Storage Service]
    end

    subgraph LLM[LiteLLM Proxy litellm.amzur.com]
      GPT[GPT-4o<br/>text + vision]
    end

    DB[(Supabase<br/>Postgres)]
    FS[(Local /uploads volume)]

    User -->|HTTPS| UI
    UI -->|fetch /api/*| API
    API --> STOR --> FS
    API --> PIPE --> GRAPH
    GRAPH --> OCRSVC
    GRAPH -->|extraction / correction| GPT
    OCRSVC -->|vision fallback| GPT
    PIPE -->|async SQLAlchemy| DB
    API -->|read| DB
    UI -.poll 1.5s.- API
```

---

## 2. Agent orchestration (LangGraph)

```mermaid
stateDiagram-v2
    [*] --> ocr_agent
    ocr_agent --> extraction_agent : text + strategy
    extraction_agent --> validation_agent : raw JSON
    validation_agent --> formatter_agent : is_valid == true
    validation_agent --> correction_agent : !is_valid AND attempts < MAX
    validation_agent --> formatter_agent : attempts >= MAX (give up)
    correction_agent --> validation_agent : revised JSON
    formatter_agent --> [*] : final_json + status
```

| Node | File | LLM? | Tooling |
| --- | --- | --- | --- |
| `ocr_agent` | [backend/app/agents/ocr_agent.py](../backend/app/agents/ocr_agent.py) | optional (vision fallback) | pdfplumber → pytesseract → pypdfium2 → GPT-4o Vision |
| `extraction_agent` | [backend/app/agents/extraction_agent.py](../backend/app/agents/extraction_agent.py) | GPT-4o (text) | LangChain `ChatOpenAI`, JSON fence-strip regex |
| `validation_agent` | [backend/app/agents/validation_agent.py](../backend/app/agents/validation_agent.py) | none | Pure-Python rule engine + confidence score |
| `correction_agent` | [backend/app/agents/correction_agent.py](../backend/app/agents/correction_agent.py) | GPT-4o (text) | Reflection prompt with error list |
| `formatter_agent` | [backend/app/agents/formatter_agent.py](../backend/app/agents/formatter_agent.py) | none | Pydantic `InvoiceData` coercion → ISO dates |

**Loop bound:** `MAX_CORRECTION_ATTEMPTS = 2` (configurable via env).

---

## 3. End-to-end request flow

```mermaid
sequenceDiagram
    autonumber
    participant U as User
    participant FE as React SPA
    participant API as FastAPI
    participant BG as BackgroundTasks
    participant G as LangGraph
    participant L as LiteLLM (GPT-4o)
    participant DB as Postgres

    U->>FE: Drag/drop invoice (PDF/PNG)
    FE->>API: POST /api/invoices/upload (multipart)
    API->>DB: INSERT if_documents (status=pending)
    API->>BG: schedule run_invoice_pipeline(document_id)
    API-->>FE: 202 { document_id }
    FE->>FE: navigate /invoices/{id}

    loop poll every 1.5 s while pending|processing
        FE->>API: GET /api/invoices/{id}
        API->>DB: SELECT joined record
        API-->>FE: InvoiceDetail JSON
    end

    BG->>G: invoke(InvoiceState)
    G->>G: ocr_agent (pdfplumber/tesseract)
    G->>L: extraction prompt + OCR text
    L-->>G: raw JSON
    G->>G: validation_agent (rules)
    alt invalid AND attempts < MAX
        G->>L: correction prompt (errors)
        L-->>G: revised JSON
        G->>G: validation_agent
    end
    G->>G: formatter_agent (Pydantic)
    BG->>DB: UPSERT extracted_data + logs
    BG->>DB: UPDATE if_documents status=completed|needs_review
    FE-->>U: Render JSON + confidence ring
```

---

## 4. Data model

```mermaid
erDiagram
    if_documents ||--o| if_extracted_data : "1:1"
    if_documents ||--o{ if_validation_logs : "1:N"
    if_documents ||--o{ if_correction_logs : "1:N"

    if_documents {
        uuid id PK
        text filename
        text path
        text mime_type
        text status "pending|processing|completed|needs_review|failed"
        text error
        timestamptz uploaded_at
        text review_reason
        timestamptz reviewed_at
    }
    if_extracted_data {
        int id PK
        uuid document_id FK
        json json_data
        float confidence_score
        timestamptz created_at
    }
    if_validation_logs {
        int id PK
        uuid document_id FK
        text rule
        text status "passed|failed"
        text detail
        timestamptz created_at
    }
    if_correction_logs {
        int id PK
        uuid document_id FK
        int attempt
        json before_json
        json after_json
        text reason
        timestamptz created_at
    }
```

All FKs cascade on delete. Tables defined in [backend/app/models/document.py](../backend/app/models/document.py); migrations in [backend/alembic/versions/](../backend/alembic/versions).

---

## 5. Deployment topology

```mermaid
flowchart TB
    subgraph Host[Dev workstation / Docker host]
      subgraph Compose[docker-compose.yml]
        BE[backend container<br/>python:3.11-slim<br/>port 8001<br/>tesseract + poppler]
        FE[frontend container<br/>node:20-alpine<br/>port 5174<br/>Vite dev server]
        VOL[(uploads volume)]
      end
    end

    SB[(Supabase Postgres)]
    LL[LiteLLM Proxy]

    FE -->|/api proxy| BE
    BE --> VOL
    BE -->|asyncpg| SB
    BE -->|HTTPS| LL
```

- **Backend:** `uvicorn app.main:app --host 0.0.0.0 --port 8001`, auto-runs `alembic upgrade head` on startup.
- **Frontend:** Vite dev server with `/api` proxied to `http://localhost:8001`.
- **Reused infra:** `LITELLM_PROXY_URL`, `LITELLM_API_KEY`, and `DATABASE_URL` from AI_Forge.

---

## 6. Cross-cutting concerns

| Concern | Implementation |
| --- | --- |
| **Auth** | Trusted-network in dev; production would front with Amzur SSO + JWT (same pattern as AI_Forge). |
| **CORS** | `Settings.frontend_url` allowed origin in [backend/app/main.py](../backend/app/main.py). |
| **File safety** | UUID-renamed files; size cap `MAX_UPLOAD_MB=20`; whitelisted MIMEs. |
| **Observability** | Structured logging via [backend/app/core/logging.py](../backend/app/core/logging.py); per-node logs in pipeline. |
| **Resilience** | Bounded correction loop, OCR fallback chain, Pydantic coercion never crashes formatter. |
| **Audit trail** | Every validation rule + correction attempt persisted; HITL overrides stamp `review_reason` and `reviewed_at`. |

---

## 7. Why this design

- **LangGraph** gives an explicit, debuggable DAG with conditional routing — much clearer than ad-hoc chains.
- **Validation as code, not as LLM**: deterministic arithmetic rules avoid hallucinated approvals.
- **Self-correction loop** is bounded — prevents runaway costs and infinite retries.
- **Human-in-the-loop** is a first-class status (`needs_review`) instead of a hack.
- **LiteLLM proxy** decouples app code from any single vendor; swap GPT-4o → Claude → Gemini via config.
