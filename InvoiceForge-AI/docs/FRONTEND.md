# InvoiceForge-AI — Frontend Features

React 18 + Vite single-page application that lets users upload invoices, monitor the AI pipeline, inspect extracted JSON, and perform human-in-the-loop overrides.

> For the system-wide diagram see [ARCHITECTURE.md](./ARCHITECTURE.md).

---

## 1. Feature Catalogue

| # | Feature | Module |
|---|---|---|
| F-01 | Drag-and-drop upload with live preview | [`pages/UploadPage.tsx`](../frontend/src/pages/UploadPage.tsx) |
| F-02 | Auto-navigation to processing view after upload | [`pages/UploadPage.tsx`](../frontend/src/pages/UploadPage.tsx) |
| F-03 | Real-time status polling (1.5 s) while pipeline runs | [`pages/ResultsPage.tsx`](../frontend/src/pages/ResultsPage.tsx) |
| F-04 | Side-by-side **document ‖ extracted JSON** view | [`pages/ResultsPage.tsx`](../frontend/src/pages/ResultsPage.tsx) |
| F-05 | KeyFacts chips (Invoice #, Vendor, Date, Due, Total, Tax) | [`pages/ResultsPage.tsx`](../frontend/src/pages/ResultsPage.tsx) |
| F-06 | Collapsible syntax-highlighted JSON tree with copy | [`components/JsonView.tsx`](../frontend/src/components/JsonView.tsx) |
| F-07 | Animated SVG confidence ring | [`pages/ResultsPage.tsx`](../frontend/src/pages/ResultsPage.tsx) |
| F-08 | Validation log card (passed / failed list) | [`pages/ResultsPage.tsx`](../frontend/src/pages/ResultsPage.tsx) |
| F-09 | Correction-attempts viewer (before/after diff) | [`pages/ResultsPage.tsx`](../frontend/src/pages/ResultsPage.tsx) |
| F-10 | HITL JSON editor with original-document preview | [`pages/ReviewPage.tsx`](../frontend/src/pages/ReviewPage.tsx) |
| F-11 | "Format JSON" beautifier + parse-error feedback | [`pages/ReviewPage.tsx`](../frontend/src/pages/ReviewPage.tsx) |
| F-12 | "Human reviewed" audit banner on Results page | [`pages/ResultsPage.tsx`](../frontend/src/pages/ResultsPage.tsx) |
| F-13 | Dashboard with gradient stat tiles + recent table | [`pages/DashboardPage.tsx`](../frontend/src/pages/DashboardPage.tsx) |
| F-14 | Auto-refreshing dashboard (3 s) | [`pages/DashboardPage.tsx`](../frontend/src/pages/DashboardPage.tsx) |
| F-15 | Colour-coded status badges | [`components/StatusBadge.tsx`](../frontend/src/components/StatusBadge.tsx) |
| F-16 | Universal file preview (PDF iframe / image tag) | [`components/FilePreview.tsx`](../frontend/src/components/FilePreview.tsx) |
| F-17 | Sticky app shell with active-nav highlighting | [`App.tsx`](../frontend/src/App.tsx) |
| F-18 | Typed API client (TanStack Query) | [`api/client.ts`](../frontend/src/api/client.ts) |
| F-19 | Vite dev proxy `/api → :8001` | [`vite.config.ts`](../frontend/vite.config.ts) |
| F-20 | Tailwind design system (cards, badges, buttons, scrollbar) | [`index.css`](../frontend/src/index.css) |

---

## 2. Features in Detail

### F-01 · Drag-and-Drop Upload + Live Preview
- The upload zone supports both click-to-browse and drag-and-drop; it visually responds to `dragenter/dragover` with an indigo highlight.
- Accepted: `application/pdf, image/png, image/jpeg, image/webp, image/tiff`, max 20 MB.
- Selected file is shown as a chip with filename, MIME and size; a × button removes it.
- The right pane uses `URL.createObjectURL(file)` to render an **instant preview** (`<img>` for images, `<iframe>` for PDFs) before any upload happens.

### F-02 · Auto-Navigation After Upload
- On a successful `POST /upload`, the SPA navigates to `/invoices/{document_id}`, where polling takes over.

### F-03 · Real-Time Polling
- The Results page uses TanStack Query with `refetchInterval` returning 1500 ms while `status ∈ {pending, processing}`, and `false` otherwise — so the UI stops polling automatically once the pipeline finishes.

### F-04 · Side-by-Side Document ‖ JSON
- Two-column grid (`lg:grid-cols-2`): original document on the left, extracted JSON on the right.
- The "Open original ↗" link opens the same `/api/invoices/{id}/file` URL in a new tab for full-screen viewing.

### F-05 · KeyFacts Chips
- Six quick-read chips at the top of the JSON card: Invoice #, Vendor, Date, Due, Total (with currency), Tax.
- Pulled directly from `data` — no separate API call needed.

### F-06 · Collapsible JSON Tree
- `JsonView` renders any JSON value as a tree of `▾/▸` togglable nodes.
- Syntax colours: strings emerald, numbers indigo, booleans fuchsia, null slate.
- Auto-expands nodes shallower than depth 2; collapsed objects/arrays show "N keys" / "N items".
- "Copy" button writes pretty-printed JSON to the clipboard via `navigator.clipboard`.
- Custom 8 px scrollbar (`.json-scroll`) prevents the default chunky browser scrollbar.

### F-07 · Confidence Ring
- SVG `<circle>` with animated `stroke-dasharray` showing 0–100 %.
- Colour band: ≥ 90 % emerald, ≥ 70 % amber, < 70 % rose.
- Centred percentage label in bold.

### F-08 · Validation Log Card
- Bullet list of every rule; `✓` (green) for passed, `!` (rose) for failed.
- Failed rules display the backend's `detail` text (e.g. *"sum(line_items)+tax=1980.0 but total=7777.77"*).
- Header badge: **"All passed"** (emerald) or **"N failed"** (rose).

### F-09 · Correction Attempts Viewer
- Only renders when `corrections.length > 0`.
- Each attempt is a collapsible `<details>` showing the AI-generated `reason`, then a side-by-side **before / after** `JsonView` so you can diff the LLM's fix visually.

### F-10 · HITL JSON Editor
- `/invoices/:id/review` is a focused two-column workspace.
- Left: original document preview (so the reviewer can compare).
- Right: a monospace `<textarea>` (min-height 460 px, slate-50 bg, focus ring) pre-loaded with the current `data`.

### F-11 · Format & Validate
- A "Format" button parses+re-stringifies the JSON (`JSON.stringify(JSON.parse(json), null, 2)`).
- Parse errors are shown inline in rose; the submit button is disabled while busy.
- An optional "Reason" input is sent alongside the new JSON.

### F-12 · "Human Reviewed" Banner
- When the backend returns a non-null `review_reason`, the Results page header card shows an amber banner with `✓ Human reviewed · {reviewed_at}` and the reason text.
- Makes the override visible to anyone re-opening the document.

### F-13 · Dashboard with Stat Tiles
- Four gradient stat cards: **Total**, **Completed**, **Needs review**, **Failed** — counts derived client-side from the summary list.
- Below: a "Recent invoices" table with columns: filename, status badge, confidence bar, uploaded timestamp, `View →`.
- Gradient confidence bar: 32 px wide pill coloured by threshold; shows numeric `%` label.

### F-14 · Dashboard Auto-Refresh
- TanStack Query with `refetchInterval: 3000` — the dashboard ticks every 3 s without manual refresh.

### F-15 · Status Badges
- `StatusBadge` maps each backend status to a pill: completed (emerald), needs_review (amber), failed (rose), processing (sky), pending (slate).
- Single component reused across Results, Dashboard, and Review pages.

### F-16 · Universal File Preview
- `FilePreview` detects PDFs by MIME or extension; renders `<iframe height=680>` for PDFs and `<img>` for everything else.
- Used identically on Upload (local objectURL), Results, and Review pages.

### F-17 · App Shell
- Sticky header (`sticky top-0 backdrop-blur`) with a gradient "IF" logo tile and "InvoiceForge AI" wordmark.
- Two `NavLink`s — Upload, Dashboard — with active-state colouring (`bg-indigo-100 text-indigo-700`).
- Page content is capped at `max-w-6xl mx-auto p-6` for readability on large monitors.

### F-18 · Typed API Client
- All HTTP traffic flows through `frontend/src/api/client.ts`:
  - `uploadInvoice(file)`
  - `listInvoices()`
  - `getInvoice(id)`
  - `reviewInvoice(id, data, reason?)`
  - `invoiceFileUrl(id)` *(URL builder; used directly in `<img>`/`<iframe>` `src`)*
- Throws on non-2xx so TanStack Query surfaces errors uniformly.
- Strong types: `InvoiceSummary`, `InvoiceDetail` (including `review_reason`, `reviewed_at`, `validations[]`, `corrections[]`).

### F-19 · Vite Dev Proxy
- `vite.config.ts` proxies `/api/*` → `http://localhost:8001` so the SPA can run on port 5174 without CORS friction during development.

### F-20 · Design System (Tailwind)
Component classes defined in `@layer components` in [`index.css`](../frontend/src/index.css):

| Class | Purpose |
|---|---|
| `.card` | White/80 backdrop, slate border, rounded-2xl, soft shadow |
| `.card-header` | Padding, bottom border, flex justify-between |
| `.card-title` | Uppercase, small, slate-700 |
| `.badge` | Inline-flex rounded pill with ring |
| `.btn-primary` | Indigo-600 → hover indigo-500 |
| `.btn-ghost` | Slate border, transparent bg, subtle hover |
| `.btn-warning` | Amber-500 — used for "Review & override" |
| `.json-scroll` | Custom slim scrollbar inside JSON viewer |

Global background: `from-slate-50 via-white to-indigo-50` gradient.

---

## 3. Routing Map

| Path | Component | Purpose |
|---|---|---|
| `/` | `UploadPage` | Drag-drop upload + live preview |
| `/dashboard` | `DashboardPage` | Stats + recent invoices table |
| `/invoices/:id` | `ResultsPage` | Document ‖ extracted JSON + validations + corrections |
| `/invoices/:id/review` | `ReviewPage` | HITL editor with original preview |

---

## 4. Tech Stack

| Layer | Library | Version |
|---|---|---|
| Framework | React | 18.3 |
| Build tool | Vite | 5.4 |
| Language | TypeScript | 5.6 |
| Styling | Tailwind CSS | 3.4 |
| Routing | React Router | 6.26 |
| Data fetching | TanStack Query | 5.59 |
| Linting | ESLint | (config in `eslint.config.js`) |

---

## 5. Local Dev Cheatsheet

```powershell
cd frontend
npm install
npm run dev        # http://localhost:5174  (proxies /api → :8001)
npm run build      # production bundle in dist/
npm run preview    # serve the build locally
npm run lint
```
