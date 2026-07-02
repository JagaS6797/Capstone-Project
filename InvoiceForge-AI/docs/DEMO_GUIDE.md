# InvoiceForge-AI — Demonstration Guide

> Use this as the **single playbook** for the capstone demo.
> Sections map 1:1 to the rubric: **application walkthrough → code walkthrough → tools & techniques → architecture**.

---

## 0. Pre-flight checklist (run 15 min before demo)

```powershell
# 1. Backend is up
cd C:\Users\JagadeshCH\Documents\Trainings\Capstone\InvoiceForge-AI\backend
.\.venv\Scripts\Activate.ps1
alembic upgrade head
uvicorn app.main:app --reload --port 8001
# Hit http://localhost:8001/health → { "status": "ok" }

# 2. Frontend is up (new terminal)
cd ..\frontend
npm run dev
# Hit http://localhost:5174

# 3. LiteLLM creds present
Get-Content ..\backend\.env.dev | Select-String "LITELLM|DATABASE_URL"

# 4. Sample invoices ready
dir ..\tests-e2e\*.pdf, ..\tests-e2e\*.png
```

**Tabs to pre-open:**
1. http://localhost:5174 (Upload page)
2. http://localhost:5174/dashboard (Dashboard)
3. http://localhost:8001/docs (Swagger)
4. VS Code with these files pinned:
   - [backend/app/workflows/invoice_graph.py](../backend/app/workflows/invoice_graph.py)
   - [backend/app/agents/validation_agent.py](../backend/app/agents/validation_agent.py)
   - [backend/app/agents/correction_agent.py](../backend/app/agents/correction_agent.py)
   - [backend/app/services/ocr.py](../backend/app/services/ocr.py)
   - [frontend/src/pages/ResultsPage.tsx](../frontend/src/pages/ResultsPage.tsx)
5. [docs/ARCHITECTURE.md](ARCHITECTURE.md) (Mermaid preview side-by-side)

---

## 1. Application walkthrough (≈ 7 min)

### Scene 1 — Upload a clean invoice (happy path)

**File:** [tests-e2e/good_invoice.pdf](../tests-e2e/good_invoice.pdf)

**Script:**
> "I'll start by uploading a well-formed invoice. The frontend is React 19 with Vite,
> Tailwind, and TanStack Query. Drag-drop goes through a `FilePreview` component
> that detects the MIME and renders an inline preview before submission."

Actions:
1. Drag `good_invoice.pdf` onto the drop zone.
2. Click **Upload**.
3. Browser navigates to `/invoices/{id}`.

**Point out on screen:**
- Status badge transitions **pending → processing → completed** (polling at 1.5 s).
- **Confidence ring** appears (target > 0.85 for clean invoices).
- Side-by-side: original PDF on left, structured JSON tree on right.
- **Validation log** below: each rule listed as `passed`.

### Scene 2 — Image OCR fallback

**File:** [tests-e2e/sample_invoice.png](../tests-e2e/sample_invoice.png)

**Script:**
> "PDFs with embedded text use pdfplumber. For scanned images we fall through
> to Tesseract, and if Tesseract returns gibberish we escalate to GPT-4o Vision.
> The strategy used is recorded so we can audit cost vs accuracy."

Actions:
1. Upload the PNG.
2. On the Results page, expand the **OCR strategy** field — should show `tesseract-image`.

### Scene 3 — Self-correction loop

**File:** [tests-e2e/bad_invoice.pdf](../tests-e2e/bad_invoice.pdf) (line items deliberately don't sum to total)

**Script:**
> "Now the interesting case. This invoice has a numeric mismatch.
> The validation agent is **pure Python** — no LLM — so it catches the arithmetic
> error deterministically. That triggers our **conditional edge** in LangGraph,
> which routes to the correction agent. The correction agent gets the OCR text,
> the bad JSON, and the formatted error list, and proposes a fix. We loop a
> maximum of two times before flagging for human review."

Point out:
- **Correction attempts** section shows before/after diffs.
- **Reason** column shows the LLM's stated rationale.
- If unresolved → status becomes **`needs_review`** (amber badge).

### Scene 4 — Human-in-the-loop override

**Script:**
> "When automation isn't confident, a reviewer takes over. The Review page is a
> two-pane editor — original on the left, editable JSON on the right with a
> Format button and an audit reason field."

Actions:
1. Click **Review & override**.
2. Edit one field (e.g. fix vendor name).
3. Enter reason: *"Vendor address misread by OCR — corrected from source."*
4. Submit → record now has `review_reason`, `reviewed_at`, status flips to `completed`.

### Scene 5 — Dashboard

**Script:**
> "The dashboard is the operator view. It polls every 3 seconds and shows
> aggregate counters plus the recent invoice table with confidence bars."

Actions:
1. Navigate to `/dashboard`.
2. Show the four stat cards (Total / Completed / Needs review / Failed).
3. Show a row turning green as a background job finishes.

---

## 2. Code walkthrough (≈ 8 min)

Walk these files **in this exact order** — each one is ~30 seconds.

### 2.1 `backend/app/workflows/invoice_graph.py` — the orchestration spine
[backend/app/workflows/invoice_graph.py](../backend/app/workflows/invoice_graph.py)

> "Five nodes, one conditional edge. `build_invoice_graph()` returns a compiled
> `StateGraph` — that's our pipeline."

Highlight:
- `StateGraph(InvoiceState)` constructor.
- `add_node` calls (one per agent).
- `add_conditional_edges("validation", route_after_validation, {...})` — this is the loop.

### 2.2 `backend/app/agents/state.py` — the shared bus
[backend/app/agents/state.py](../backend/app/agents/state.py)

> "Single `TypedDict` passed between nodes. No hidden globals."

### 2.3 `backend/app/agents/ocr_agent.py` + `services/ocr.py` — the multi-modal layer
[backend/app/agents/ocr_agent.py](../backend/app/agents/ocr_agent.py) · [backend/app/services/ocr.py](../backend/app/services/ocr.py)

> "Strategy chain: pdfplumber → pypdfium2 raster + Tesseract → vision fallback.
> Each strategy is tried only if the previous returns empty/garbage."

### 2.4 `backend/app/agents/extraction_agent.py` — prompt → JSON
[backend/app/agents/extraction_agent.py](../backend/app/agents/extraction_agent.py)

> "LangChain `ChatOpenAI` pointed at our LiteLLM proxy. System prompt enforces
> the canonical schema; a regex strips markdown fences before `json.loads`."

Show:
- The fence-strip regex.
- The `EXTRACTION_SYSTEM_PROMPT` in [backend/app/ai/prompts.py](../backend/app/ai/prompts.py).

### 2.5 `backend/app/agents/validation_agent.py` — deterministic rules
[backend/app/agents/validation_agent.py](../backend/app/agents/validation_agent.py)

> "No LLM here on purpose. Arithmetic is something LLMs are bad at — we use Python.
> Each failing rule lowers confidence by 0.15."

Show:
- The four required-field checks.
- `line_items_sum_matches_total` with ±0.02 tolerance.
- `route_after_validation` (the conditional edge function).

### 2.6 `backend/app/agents/correction_agent.py` — the reflection loop
[backend/app/agents/correction_agent.py](../backend/app/agents/correction_agent.py)

> "Same model as extraction, but a different prompt. Inputs: OCR text, current
> JSON, formatted error list. We log before/after into `if_correction_logs`
> so reviewers can see what the model changed and why."

### 2.7 `backend/app/services/pipeline.py` — async runner + persistence
[backend/app/services/pipeline.py](../backend/app/services/pipeline.py)

> "Runs the compiled graph in a `BackgroundTask`, then upserts the final state
> into Postgres. Status moves to `completed` or `needs_review` based on
> `is_valid` and `correction_attempts`."

### 2.8 `backend/app/api/invoices.py` — the REST surface
[backend/app/api/invoices.py](../backend/app/api/invoices.py)

> "Five endpoints. Notice `/upload` returns immediately with 202 — heavy work
> runs in BackgroundTasks so the UI can poll."

Show the route table from Swagger (http://localhost:8001/docs).

### 2.9 `backend/app/models/document.py` — schema
[backend/app/models/document.py](../backend/app/models/document.py)

> "Four tables, all FK-cascaded. Note the JSON columns for `json_data`,
> `before_json`, `after_json` — Postgres native jsonb."

### 2.10 `frontend/src/pages/ResultsPage.tsx` — polling + render
[frontend/src/pages/ResultsPage.tsx](../frontend/src/pages/ResultsPage.tsx)

> "TanStack Query with `refetchInterval: 1500` while status is pending/processing.
> Polling stops automatically when terminal status is reached."

Highlight: `useQuery({ queryKey, queryFn, refetchInterval: ... })`.

### 2.11 `frontend/src/pages/ReviewPage.tsx` — HITL editor
[frontend/src/pages/ReviewPage.tsx](../frontend/src/pages/ReviewPage.tsx)

> "Monospace textarea bound to local state, Format button, reason field.
> Submit calls `POST /api/invoices/{id}/review` which is the audit-trail
> mutation."

---

## 3. Tools & techniques explanation (≈ 5 min)

### Toolchain map

| Layer | Tool | Why we chose it |
| --- | --- | --- |
| **Orchestration** | **LangGraph** | Explicit DAG with typed state and conditional routing — debuggable, testable, replayable. Beats chaining LangChain Runnables for loops. |
| **LLM access** | **LiteLLM proxy** | Single endpoint for many providers; reuses Amzur infra; rate-limit + cost control centralised. |
| **Model** | **GPT-4o** | Strong structured-output behaviour + vision capability in one model = simpler architecture. |
| **OCR primary** | **pdfplumber** | Pulls embedded text layer — free, deterministic, instant for digital PDFs. |
| **OCR fallback** | **pytesseract + pypdfium2** | Local rasterisation; no Poppler system dep on Windows. |
| **OCR final** | **GPT-4o Vision** | Last resort for low-quality scans; we record the choice so cost is auditable. |
| **Validation** | **Pure Python rules** | Arithmetic is deterministic; LLMs hallucinate sums. Rules are 30 lines and 100% testable. |
| **Schema** | **Pydantic v2** | Coerces dates/floats, strips unknown fields, gives us free JSON schema for the prompt. |
| **API** | **FastAPI + BackgroundTasks** | Async-native, OpenAPI docs free, BG tasks avoid blocking the upload. |
| **DB** | **SQLAlchemy 2.0 async + Alembic** | Mature async ORM, declarative migrations, Supabase-compatible. |
| **Storage** | **Supabase Postgres** | Hosted, JWT-ready, shares infra with AI_Forge. |
| **Frontend** | **React 19 + Vite + TanStack Query** | Modern hooks, instant HMR, polling/caching built-in. |
| **Styling** | **Tailwind CSS v3** | Utility-first, design tokens in `index.css` component layer. |
| **Packaging** | **docker-compose** | One command to bring backend + frontend up identically on any host. |

### Techniques demonstrated (rubric mapping)

1. **Multi-modal AI** — PDF text + image OCR + vision LLM in one pipeline.
2. **Agentic orchestration** — five named LangGraph agents with explicit responsibilities.
3. **Conditional routing** — `route_after_validation` chooses correction vs formatter at runtime.
4. **Bounded retry / reflection** — `MAX_CORRECTION_ATTEMPTS = 2` prevents runaway loops.
5. **Structured output** — Pydantic schema is the contract; LLM is coerced into it.
6. **Confidence scoring** — quantitative trust signal surfaced to the UI.
7. **Human-in-the-loop** — `needs_review` status + audit-stamped override endpoint.
8. **Defensive prompting** — system prompt enforces JSON-only; client-side fence-strip regex.
9. **Determinism where it matters** — arithmetic rules in code, not in prompts.
10. **Observability** — every rule outcome and every correction attempt persisted.
11. **Cost control** — vision model only on Tesseract failure; OCR strategy logged.
12. **Vendor independence** — LiteLLM proxy means we can swap models via env var.

---

## 4. Architecture explanation (≈ 5 min)

Open [docs/ARCHITECTURE.md](ARCHITECTURE.md) side-by-side with the running app.

Walk the four diagrams in order:

1. **System overview** — *"This is the container diagram. Three runtime concerns:
   browser, FastAPI server, and external services (LiteLLM + Supabase)."*
2. **Agent orchestration (LangGraph)** — *"This is the state machine. The dotted
   arrow back from correction → validation is the loop; the conditional
   transition out of validation is the routing function I showed earlier."*
3. **End-to-end request flow** — *"This is the sequence. Notice the 202
   response is immediate; everything heavy happens in BackgroundTasks while
   the frontend polls."*
4. **Data model (ERD)** — *"Four tables. One master, one 1:1 for the latest
   JSON, two append-only logs for full audit. FKs cascade so deleting a
   document is clean."*
5. **Deployment topology** — *"Two containers via docker-compose; backend reuses
   AI_Forge's LiteLLM + Supabase credentials."*

Close with the **"Why this design"** section — three decisions that mentors
typically probe:
- Why **LangGraph** over plain LangChain?
- Why **deterministic validation** instead of an LLM judge?
- Why **bounded** correction instead of "retry until valid"?

---

## 5. Q&A prep — likely questions

| Question | One-line answer |
| --- | --- |
| Why GPT-4o and not a cheaper model? | Single model handles text + vision; swapping is one env var via LiteLLM. |
| What happens if Tesseract is missing? | Code path falls through to GPT-4o Vision; logged as `ocr_strategy=llm-vision`. |
| How do you stop infinite correction loops? | `MAX_CORRECTION_ATTEMPTS` (default 2); after that, status → `needs_review`. |
| How do you stop prompt injection in invoice text? | System prompt is fixed and not derived from user input; structured output is Pydantic-validated; we never `exec` or `eval` extracted content. |
| Why store before/after JSON, not just a diff? | Diffs are derivable; raw snapshots survive schema evolution and let us re-run validation offline. |
| Is the confidence score a probability? | No — it's a heuristic in `[0,1]` based on required-field presence and rule failures. We label it "confidence" in the UI for clarity. |
| How do you handle PII? | Files are UUID-renamed, stored in a private volume, never logged. Production would add RLS on Supabase + encryption at rest. |
| Can you swap GPT-4o for Claude? | Yes — change `LLM_MODEL` env var; LiteLLM routes accordingly. |
| Why polling instead of WebSockets? | Simplicity for a 2-week capstone; sub-2 s perceived latency. Easy upgrade path to SSE. |
| What's the failure mode if Supabase is down? | Upload still succeeds (BackgroundTask retries DB writes); user sees `failed` status; file is preserved on disk. |

---

## 6. Recovery plan if something breaks live

| Failure | Fallback |
| --- | --- |
| LiteLLM 401 / 429 | Open Swagger, show the `/api/invoices` list of past successful runs. |
| Tesseract not on PATH | Switch to `good_invoice.pdf` (text PDF, no OCR needed). |
| Frontend won't load | Demo via Swagger UI directly + show JSON responses. |
| Supabase outage | Show the pytest suite (`pytest -q`) — proves logic without DB. |
| Long correction loop | You've already shown the bounded behaviour — call it out as designed. |

---

## 7. Time budget (≈ 25 min total)

| Section | Min |
| --- | --- |
| Intro & architecture diagram | 3 |
| Application walkthrough | 7 |
| Code walkthrough | 8 |
| Tools & techniques | 5 |
| Q&A | 2+ |
