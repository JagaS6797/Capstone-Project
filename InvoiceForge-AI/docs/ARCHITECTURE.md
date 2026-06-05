# InvoiceForge-AI — Application Architecture

This document is the **single source of truth** for the technical architecture of InvoiceForge-AI. It depicts every moving part of the solution: frontend, backend, AI agents and their inter-agent communication, LLM provider integrations, data stores, external services, and the orchestration / data pipeline.

For feature-level details see:
- [BACKEND.md](./BACKEND.md)
- [FRONTEND.md](./FRONTEND.md)

---

## 1. Master Architecture Diagram

```mermaid
flowchart TB
    %% ===== USER LAYER =====
    User([👤 User<br/>Browser])

    %% ===== FRONTEND =====
    subgraph FE["🖥️ Frontend — React 18 + Vite (port 5174)"]
        direction TB
        UPLOAD["UploadPage<br/>(drag-drop + live preview)"]
        DASH["DashboardPage<br/>(stats + table)"]
        RESULTS["ResultsPage<br/>(file ‖ JSON + validation)"]
        REVIEW["ReviewPage<br/>(HITL JSON editor)"]
        QC[("TanStack Query<br/>cache + polling")]
        APICLI["api/client.ts<br/>(typed fetch wrappers)"]

        UPLOAD --> APICLI
        DASH --> APICLI
        RESULTS --> APICLI
        REVIEW --> APICLI
        APICLI <--> QC
    end

    %% ===== BACKEND API =====
    subgraph BE["⚙️ Backend — FastAPI (async, port 8001)"]
        direction TB
        subgraph APILAYER["REST API Layer"]
            EP_UPLOAD["POST /upload"]
            EP_LIST["GET /"]
            EP_GET["GET /{id}"]
            EP_FILE["GET /{id}/file"]
            EP_REVIEW["POST /{id}/review"]
            EP_HEALTH["GET /health"]
        end
        STORAGE_SVC["Storage Service<br/>(MIME/size validation,<br/>UUID-named on-disk)"]
        BGTASK["BackgroundTasks<br/>(async dispatcher)"]
        PIPELINE["Pipeline Orchestrator<br/>(status transitions,<br/>persistence)"]
    end

    %% ===== AI AGENTS (LangGraph) =====
    subgraph GRAPH["🧠 LangGraph Workflow — StateGraph(InvoiceState)"]
        direction TB
        OCR_AG["🔍 ocr_agent<br/>(picks OCR strategy)"]
        EXT_AG["📄 extraction_agent<br/>(OCR text → JSON)"]
        VAL_AG{{"✅ validation_agent<br/>(deterministic rules<br/>+ confidence)"}}
        COR_AG["🛠️ correction_agent<br/>(loop, max 2x)"]
        FMT_AG["📦 formatter_agent<br/>(canonical InvoiceData)"]

        OCR_AG --> EXT_AG
        EXT_AG --> VAL_AG
        VAL_AG -- valid --> FMT_AG
        VAL_AG -- "!valid &<br/>attempts < 2" --> COR_AG
        VAL_AG -- "!valid &<br/>attempts == 2" --> FMT_AG
        COR_AG --> VAL_AG
    end

    %% ===== OCR SERVICE =====
    subgraph OCRSVC["🔤 OCR Service (fallback chain)"]
        direction LR
        S1["pdfplumber<br/>(text layer)"]
        S2["pytesseract<br/>(image OCR)"]
        S3["pypdfium2<br/>(PDF rasterise)"]
        S4["GPT-4o Vision<br/>(LLM OCR fallback)"]
        S1 -.fallback.-> S2
        S2 -.fallback.-> S4
        S3 --> S2
    end

    %% ===== AI / LLM =====
    subgraph AILAYER["🤖 AI Clients"]
        CHAT_LLM["chat_llm<br/>(LangChain ChatOpenAI,<br/>temp=0)"]
        VIS_CLI["vision_client<br/>(openai.AsyncOpenAI)"]
        PROMPTS["Prompt Templates<br/>EXTRACTION_* / CORRECTION_*"]
        CHAT_LLM --> PROMPTS
    end

    %% ===== EXTERNAL =====
    subgraph EXT["🌐 External Providers"]
        LITELLM["🛰️ Amzur LiteLLM Proxy<br/>https://litellm.amzur.com"]
        GPT4O["GPT-4o<br/>(text + vision)"]
        LITELLM --> GPT4O
    end

    %% ===== DATA STORES =====
    subgraph DATA["💾 Data Stores"]
        direction TB
        PG[("🐘 Supabase Postgres<br/>(if_documents,<br/>if_extracted_data,<br/>if_validation_logs,<br/>if_correction_logs)")]
        DISK[("📁 Local Disk<br/>./uploads/{uuid}.{ext}")]
    end

    %% ===== EDGES =====
    User <==> FE
    APICLI -- "REST /api/invoices/*<br/>JSON / multipart" --> APILAYER

    EP_UPLOAD --> STORAGE_SVC
    EP_UPLOAD --> BGTASK
    STORAGE_SVC --> DISK
    BGTASK --> PIPELINE
    PIPELINE --> GRAPH

    EP_FILE -.streams.-> DISK
    EP_LIST --> PG
    EP_GET --> PG
    EP_REVIEW --> PG
    PIPELINE --> PG

    OCR_AG --> OCRSVC
    EXT_AG --> CHAT_LLM
    COR_AG --> CHAT_LLM
    S4 --> VIS_CLI

    CHAT_LLM --> LITELLM
    VIS_CLI --> LITELLM

    %% ===== STYLING =====
    classDef fe fill:#e0e7ff,stroke:#4338ca,color:#1e1b4b
    classDef be fill:#fef3c7,stroke:#b45309,color:#451a03
    classDef agent fill:#dcfce7,stroke:#15803d,color:#052e16
    classDef ocr fill:#fce7f3,stroke:#be185d,color:#500724
    classDef ai fill:#ede9fe,stroke:#6d28d9,color:#1e1b4b
    classDef ext fill:#cffafe,stroke:#0e7490,color:#083344
    classDef data fill:#fee2e2,stroke:#b91c1c,color:#450a0a
    classDef user fill:#fef9c3,stroke:#a16207,color:#3f2d00

    class User user
    class UPLOAD,DASH,RESULTS,REVIEW,QC,APICLI fe
    class EP_UPLOAD,EP_LIST,EP_GET,EP_FILE,EP_REVIEW,EP_HEALTH,STORAGE_SVC,BGTASK,PIPELINE be
    class OCR_AG,EXT_AG,VAL_AG,COR_AG,FMT_AG agent
    class S1,S2,S3,S4 ocr
    class CHAT_LLM,VIS_CLI,PROMPTS ai
    class LITELLM,GPT4O ext
    class PG,DISK data
```

---

## 2. Component Inventory

| # | Element | Type | Tech | Role |
|---|---|---|---|---|
| 1 | **Frontend SPA** | UI | React 18, Vite 5, TypeScript, Tailwind 3, TanStack Query 5, React Router 6 | User-facing app for upload, dashboard, results, and HITL review |
| 2 | **FastAPI REST API** | Backend | FastAPI, Uvicorn, Pydantic v2 | HTTP contract: upload, list, detail, file stream, HITL override, health |
| 3 | **Storage Service** | Backend | Python `pathlib`, `python-multipart` | MIME whitelist + size cap; persists uploads to disk as `{uuid}.{ext}` |
| 4 | **BackgroundTasks** | Backend | FastAPI native | Fire-and-forget dispatcher for pipeline runs (non-blocking upload response) |
| 5 | **Pipeline Orchestrator** | Backend | SQLAlchemy async + LangGraph | Status transitions (`pending → processing → completed/needs_review/failed`); persists results |
| 6 | **`ocr_agent`** | AI Agent | LangGraph node | Routes file to OCR Service; emits `ocr_text` + chosen `ocr_strategy` |
| 7 | **`extraction_agent`** | AI Agent | LangGraph node + GPT-4o | Converts raw OCR text into canonical `InvoiceData` JSON |
| 8 | **`validation_agent`** | AI Agent (pure-Python) | LangGraph node | Runs deterministic rules; computes confidence; routes flow |
| 9 | **`correction_agent`** | AI Agent | LangGraph node + GPT-4o | Self-heals invalid extractions (max 2 attempts); logs before/after |
| 10 | **`formatter_agent`** | AI Agent | LangGraph node + Pydantic | Coerces dict → `InvoiceData`; normalises dates to ISO |
| 11 | **OCR Service** | Service | pdfplumber, pytesseract, pypdfium2, Pillow | 4-strategy fallback chain (PDF text → PDF OCR → image OCR → LLM vision) |
| 12 | **`chat_llm`** | AI Client | LangChain `ChatOpenAI` | Text completions for extraction + correction (temp=0) |
| 13 | **`vision_client`** | AI Client | `openai.AsyncOpenAI` | Multimodal completions for OCR fallback (base64 images) |
| 14 | **Prompt Templates** | AI Asset | Python strings | `EXTRACTION_SYSTEM/USER`, `CORRECTION_SYSTEM/USER` |
| 15 | **Amzur LiteLLM Proxy** | External | LiteLLM gateway @ `https://litellm.amzur.com` | Routes all LLM traffic; provides API-key + user telemetry |
| 16 | **GPT-4o** | External LLM | OpenAI GPT-4o (text + vision) | Underlying foundation model behind LiteLLM |
| 17 | **Supabase Postgres** | Data Store | PostgreSQL 15 (managed) | Primary relational store; tables prefixed `if_*` |
| 18 | **Local Disk** | Data Store | Filesystem (`./uploads`) | Binary blobs (original uploaded PDFs/images); streamed back via `/file` |

> **Not used (intentionally):** No vector DB, no Redis cache, no message broker. The pipeline is short-lived and runs in-process via `BackgroundTasks`; LangGraph state is in-memory per request.

---

## 3. Inter-Agent Communication

LangGraph agents communicate **exclusively** by reading from and writing to a shared `InvoiceState` dict (no direct method calls between agents). This makes each agent a pure function of state-in → state-out, which simplifies testing and enables conditional routing.

```mermaid
flowchart LR
    subgraph STATE["🗂️ Shared InvoiceState (TypedDict)"]
        direction TB
        F1[document_id, file_path, mime_type]
        F2[ocr_text, ocr_strategy]
        F3[extracted, error]
        F4[validation_issues, is_valid, confidence]
        F5[correction_attempts, correction_history]
        F6[final_json]
    end

    A1[ocr_agent] -->|writes F2| STATE
    STATE -->|reads F2| A2[extraction_agent]
    A2 -->|writes F3| STATE
    STATE -->|reads F3| A3[validation_agent]
    A3 -->|writes F4| STATE
    STATE -->|reads F3+F4| A4[correction_agent]
    A4 -->|writes F3+F5| STATE
    STATE -->|reads F3| A5[formatter_agent]
    A5 -->|writes F6| STATE
```

**Routing decision** — after `validation_agent` runs, `route_after_validation(state)` reads `is_valid` and `correction_attempts` to pick the next node (`formatter` or `correction`).

---

## 4. Orchestration & Data Pipeline

End-to-end data flow for a single invoice upload:

```mermaid
sequenceDiagram
    autonumber
    participant U as 👤 User
    participant FE as 🖥️ Frontend
    participant API as ⚙️ FastAPI
    participant FS as 📁 Disk
    participant BG as 🔁 BackgroundTask
    participant G as 🧠 LangGraph
    participant OCR as 🔤 OCR Service
    participant LLM as 🤖 LiteLLM → GPT-4o
    participant DB as 🐘 Postgres

    U->>FE: Drag-drop invoice
    FE->>API: POST /upload (multipart)
    API->>FS: write {uuid}.{ext}
    API->>DB: INSERT Document(status=pending)
    API->>BG: enqueue process_document(id)
    API-->>FE: 200 {document_id}
    FE->>FE: navigate /invoices/{id}
    loop poll every 1.5s
        FE->>API: GET /invoices/{id}
        API-->>FE: status=processing
    end

    BG->>DB: UPDATE status=processing
    BG->>G: ainvoke(InvoiceState)

    G->>OCR: extract_text(path, mime)
    OCR->>OCR: try pdfplumber
    alt < 40 chars
        OCR->>OCR: try pytesseract (rasterise via pypdfium2)
    end
    alt still empty
        OCR->>LLM: vision OCR (base64 images)
        LLM-->>OCR: transcribed text
    end
    OCR-->>G: ocr_text + strategy

    G->>LLM: extraction prompt + ocr_text
    LLM-->>G: InvoiceData JSON

    G->>G: validation_agent (rules + confidence)

    alt validation failed AND attempts<2
        loop max 2 attempts
            G->>LLM: correction prompt (errors + current JSON)
            LLM-->>G: corrected JSON
            G->>G: re-run validation
        end
    end

    G->>G: formatter_agent (canonical InvoiceData)
    G-->>BG: final_state

    BG->>DB: INSERT ExtractedData
    BG->>DB: INSERT ValidationLog[]
    BG->>DB: INSERT CorrectionLog[]
    BG->>DB: UPDATE status=completed | needs_review

    FE->>API: GET /invoices/{id}
    API->>DB: SELECT with selectinload
    API-->>FE: InvoiceDetail
    FE->>U: render Results page

    opt needs_review
        U->>FE: edit JSON + reason
        FE->>API: POST /{id}/review
        API->>DB: UPDATE json_data, status=completed,<br/>review_reason, reviewed_at
        API-->>FE: updated InvoiceDetail
    end
```

---

## 5. Deployment Topology

```mermaid
flowchart TB
    subgraph DEV["🧑‍💻 Local Dev (default)"]
        D_FE["Vite Dev Server<br/>:5174<br/>(proxies /api → :8001)"]
        D_BE["uvicorn --reload<br/>:8001"]
    end

    subgraph DOCKER["🐳 docker-compose"]
        DC_BE["backend container<br/>(alembic upgrade head<br/>+ uvicorn)<br/>:8001<br/>volume: ./uploads"]
        DC_FE["frontend container<br/>node:20-alpine<br/>npm run dev --host<br/>:5174"]
    end

    subgraph MANAGED["☁️ Managed Services"]
        M_PG[("Supabase Postgres<br/>aws-1-ap-southeast-1")]
        M_LLM["Amzur LiteLLM<br/>litellm.amzur.com"]
        M_GPT["OpenAI GPT-4o"]
        M_LLM --> M_GPT
    end

    D_BE --> M_PG
    D_BE --> M_LLM
    DC_BE --> M_PG
    DC_BE --> M_LLM
    D_FE --> D_BE
    DC_FE --> DC_BE
```

---

## 6. Status Lifecycle

```mermaid
stateDiagram-v2
    [*] --> pending: POST /upload
    pending --> processing: pipeline starts
    processing --> completed: is_valid == true
    processing --> needs_review: rules failed after retries
    processing --> failed: unhandled exception

    needs_review --> completed: POST /review (HITL)
```

The frontend uses this lifecycle to drive UX:
- Poll while `status ∈ {pending, processing}`.
- Show **ConfidenceRing** when `confidence_score != null`.
- Show **"Review & override"** only when `status == needs_review`.
- Show **"Human reviewed"** banner when `review_reason` is set.

---

## 7. Trust & Security Boundaries

```mermaid
flowchart LR
    subgraph PUB["Public network"]
        BROWSER[Browser]
    end

    subgraph PRIV["Private (workstation / container)"]
        APP[FastAPI + LangGraph + uploads/]
    end

    subgraph TRUSTED["Trusted 3rd-party"]
        LLM_BOX[Amzur LiteLLM]
        SUPA[Supabase Postgres]
    end

    BROWSER -- "HTTPS in prod /<br/>HTTP in dev" --> APP
    APP -- "HTTPS + bearer key" --> LLM_BOX
    APP -- "TLS + pgbouncer pooler" --> SUPA
```

**Boundary controls**

| Boundary | Control |
|---|---|
| Browser → API | CORS limited to `FRONTEND_URL`; MIME whitelist + 20 MB cap on upload |
| API → LiteLLM | API key + optional `user` telemetry header |
| API → Postgres | Connection-pool URL with secret; cascade FKs |
| API → Disk | Files stored under random UUIDs to prevent path traversal |
| HITL override | Whole-object replace; original AI output preserved in `correction_logs` |

> **Not yet implemented:** authentication, per-tenant scoping, rate limiting, virus scanning, secret rotation policy.

---

*See [BACKEND.md](./BACKEND.md) and [FRONTEND.md](./FRONTEND.md) for feature-level breakdowns.*
