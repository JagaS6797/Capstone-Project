# InvoiceForge-AI — Slide Deck Outline

> 18 slides · 25 min · target audience = technical reviewers / mentors.
> Each section below maps to one slide; bullets are speaker notes.

---

## Slide 1 — Title

**InvoiceForge-AI**
*Multi-Modal Document Data Extraction · Capstone Project 3*

- Presenter name, date.
- One-line: *"An agent-orchestrated pipeline that turns invoice PDFs and images into validated JSON."*

---

## Slide 2 — Problem

- Invoices arrive in dozens of formats (PDF, scan, photo).
- Manual data entry is slow, error-prone, and unauditable.
- Off-the-shelf OCR returns text — not structured data.
- We need: **extraction + validation + correction + audit trail** in one flow.

---

## Slide 3 — Goal

- Upload any invoice → get back validated JSON in < 30 s.
- Catch arithmetic errors **deterministically** (not via LLM).
- Auto-correct with a bounded reflection loop.
- Escalate to a human reviewer when automation isn't confident.
- Persist a complete audit trail (every rule, every correction).

---

## Slide 4 — High-level architecture

> Insert: **System Overview** diagram from [docs/ARCHITECTURE.md §1](ARCHITECTURE.md#1-system-overview-c4--container-level).

- React 19 SPA ⇄ FastAPI ⇄ LangGraph ⇄ LiteLLM (GPT-4o) + Supabase.
- Stateless backend; all state in Postgres.

---

## Slide 5 — The pipeline (LangGraph)

> Insert: **Agent orchestration** state diagram from [§2](ARCHITECTURE.md#2-agent-orchestration-langgraph).

- Five nodes, one conditional edge, one bounded loop.
- State is a single `TypedDict` (`InvoiceState`).

---

## Slide 6 — Agent responsibilities

| Agent | Job | LLM? |
| --- | --- | --- |
| OCR | text out of PDF/image | optional vision fallback |
| Extraction | text → JSON | GPT-4o |
| **Validation** | **deterministic rules** | **none** |
| Correction | fix errors | GPT-4o |
| Formatter | Pydantic coerce | none |

- Talking point: arithmetic in code, language in LLM.

---

## Slide 7 — Multi-modal OCR fallback

- Strategy chain (in order, stop on first success):
  1. `pdfplumber` — embedded text layer (free, instant).
  2. `pytesseract` over `pypdfium2` raster — local, no Poppler dep.
  3. `pytesseract` over raw image.
  4. **GPT-4o Vision** — last resort, logged for cost audit.
- Selected strategy is persisted on the document record.

---

## Slide 8 — Validation as code

- Required fields: `invoice_number`, `invoice_date`, `vendor_name`, `total`.
- Arithmetic rules with ±0.02 tolerance:
  - `Σ(line_items.amount) + tax ≈ total`
  - `Σ(line_items.amount) ≈ subtotal`
- Confidence formula: `present/5 − 0.15 × failures`, clamped `[0,1]`.
- **Why not an LLM judge?** LLMs are unreliable at addition; this is 30 lines of Python and 100% testable.

---

## Slide 9 — Self-correction loop

- Triggered only when `is_valid == false` AND `attempts < MAX_CORRECTION_ATTEMPTS`.
- Prompt includes: OCR text, current JSON, formatted error list.
- Logs every attempt (before/after JSON + LLM-stated reason) into `if_correction_logs`.
- **Bounded by design** — `MAX = 2`; then status flips to `needs_review`.

---

## Slide 10 — Human-in-the-loop

- `needs_review` is a first-class status, not an error.
- Two-pane editor: original on left, editable JSON on right.
- Submitter records a **reason** — audit field on `if_documents`.
- After override, status → `completed`; original extraction preserved in logs.

---

## Slide 11 — End-to-end sequence

> Insert: **Sequence diagram** from [§3](ARCHITECTURE.md#3-end-to-end-request-flow).

- POST returns 202 immediately.
- BackgroundTask runs the graph.
- Frontend polls every 1.5 s; stops on terminal status.

---

## Slide 12 — Data model

> Insert: **ERD** from [§4](ARCHITECTURE.md#4-data-model).

- 1 master + 1 latest-snapshot + 2 append-only logs.
- All FKs cascade on delete.
- JSONB columns hold the canonical extraction and the before/after pair.

---

## Slide 13 — REST API surface

| Method | Path | Purpose |
| --- | --- | --- |
| POST | `/api/invoices/upload` | accept file, enqueue pipeline |
| GET | `/api/invoices` | list (dashboard) |
| GET | `/api/invoices/{id}` | full detail (poll target) |
| GET | `/api/invoices/{id}/file` | original file preview |
| POST | `/api/invoices/{id}/review` | HITL override |

- All schemas auto-documented in Swagger (`/docs`).

---

## Slide 14 — Frontend at a glance

- React 19 + Vite + TanStack Query + Tailwind.
- Four routes: `/`, `/dashboard`, `/invoices/:id`, `/invoices/:id/review`.
- Polling lives in `useQuery({ refetchInterval })` — no manual `setInterval`.
- Components: `FilePreview`, `JsonView`, `StatusBadge`.
- Dev server proxies `/api` → `localhost:8001`.

---

## Slide 15 — Tools & techniques scorecard

- **Frameworks:** FastAPI · LangGraph · LangChain · SQLAlchemy 2.0 async · Alembic · React 19 · Vite · TanStack Query · Tailwind.
- **AI:** GPT-4o (text + vision) via LiteLLM proxy · Pydantic structured output.
- **OCR:** pdfplumber · pytesseract · pypdfium2 · vision fallback.
- **Infra:** Supabase Postgres · docker-compose · pytest.
- **Techniques:** agentic orchestration · conditional routing · bounded reflection · confidence scoring · HITL · audit logging · vendor-agnostic LLM routing.

---

## Slide 16 — Live demo

- Demo files: [tests-e2e/good_invoice.pdf](../tests-e2e/good_invoice.pdf), [sample_invoice.png](../tests-e2e/sample_invoice.png), [bad_invoice.pdf](../tests-e2e/bad_invoice.pdf).
- Flow:
  1. **Happy path** — clean PDF, watch status transitions, confidence ring.
  2. **Image OCR** — PNG, point out `ocr_strategy=tesseract-image`.
  3. **Correction loop** — bad PDF, show before/after diff in UI.
  4. **HITL** — open Review page, edit, submit with reason.
  5. **Dashboard** — aggregate view with auto-refresh.

---

## Slide 17 — What I'd add next

- Async **job queue** (Celery / RQ) for horizontal scale.
- **SSE/WebSocket** stream instead of polling.
- **Multi-page invoice** chunking + page-level confidence.
- **Vendor catalogue** lookup for fuzzy-match correction.
- **Cost dashboard** per OCR strategy and per LLM call.
- **RLS** + SSO when deployed beyond the dev workstation.

---

## Slide 18 — Q&A

- Likely questions answered in [DEMO_GUIDE.md §5](DEMO_GUIDE.md#5-qa-prep--likely-questions).
- Recovery plan if anything breaks live: [DEMO_GUIDE.md §6](DEMO_GUIDE.md#6-recovery-plan-if-something-breaks-live).

> **Thank you. Questions?**
