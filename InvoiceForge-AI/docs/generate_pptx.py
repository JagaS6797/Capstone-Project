"""Generate the InvoiceForge-AI capstone demo PowerPoint deck.

Run from the repo root (or anywhere — paths are absolute):

    python docs/generate_pptx.py

Produces: docs/InvoiceForge-AI-Capstone-Demo.pptx
"""
from __future__ import annotations

from pathlib import Path

from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import PP_ALIGN
from pptx.util import Inches, Pt

# ----------------------------------------------------------------------
# Theme
# ----------------------------------------------------------------------
INDIGO = RGBColor(0x4F, 0x46, 0xE5)
SLATE_900 = RGBColor(0x0F, 0x17, 0x2A)
SLATE_600 = RGBColor(0x47, 0x55, 0x69)
SLATE_300 = RGBColor(0xCB, 0xD5, 0xE1)
SLATE_50 = RGBColor(0xF8, 0xFA, 0xFC)
EMERALD = RGBColor(0x05, 0x96, 0x69)
AMBER = RGBColor(0xD9, 0x77, 0x06)
ROSE = RGBColor(0xE1, 0x1D, 0x48)
WHITE = RGBColor(0xFF, 0xFF, 0xFF)

OUT = Path(__file__).resolve().parent / "InvoiceForge-AI-Capstone-Demo.pptx"


def new_deck() -> Presentation:
    prs = Presentation()
    prs.slide_width = Inches(13.333)
    prs.slide_height = Inches(7.5)
    return prs


def add_background(slide, color=SLATE_50):
    bg = slide.shapes.add_shape(
        MSO_SHAPE.RECTANGLE, 0, 0, slide.part.package.presentation_part.presentation.slide_width,
        slide.part.package.presentation_part.presentation.slide_height,
    )
    bg.fill.solid()
    bg.fill.fore_color.rgb = color
    bg.line.fill.background()
    # Send to back by re-ordering: pptx doesn't have a direct API, so we keep it first
    # by inserting before all others — for blank layouts this is fine because we add bg first.
    return bg


def add_textbox(slide, left, top, width, height, text, *, size=18, bold=False,
                color=SLATE_900, align=PP_ALIGN.LEFT, font="Calibri"):
    box = slide.shapes.add_textbox(left, top, width, height)
    tf = box.text_frame
    tf.word_wrap = True
    tf.margin_left = Inches(0)
    tf.margin_right = Inches(0)
    tf.margin_top = Inches(0)
    tf.margin_bottom = Inches(0)
    lines = text.split("\n") if isinstance(text, str) else text
    for i, line in enumerate(lines):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.alignment = align
        run = p.add_run()
        run.text = line
        run.font.name = font
        run.font.size = Pt(size)
        run.font.bold = bold
        run.font.color.rgb = color
    return box


def add_bullets(slide, left, top, width, height, items, *, size=18, color=SLATE_900):
    box = slide.shapes.add_textbox(left, top, width, height)
    tf = box.text_frame
    tf.word_wrap = True
    for i, item in enumerate(items):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.alignment = PP_ALIGN.LEFT
        p.level = 0
        run = p.add_run()
        run.text = f"\u2022  {item}"
        run.font.name = "Calibri"
        run.font.size = Pt(size)
        run.font.color.rgb = color
        p.space_after = Pt(6)
    return box


def add_header_bar(slide, title_text, subtitle_text=None):
    # Top indigo accent bar
    bar = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, 0, 0, Inches(13.333), Inches(0.45))
    bar.fill.solid()
    bar.fill.fore_color.rgb = INDIGO
    bar.line.fill.background()

    add_textbox(slide, Inches(0.55), Inches(0.6), Inches(12.3), Inches(0.7),
                title_text, size=30, bold=True, color=SLATE_900)
    if subtitle_text:
        add_textbox(slide, Inches(0.55), Inches(1.25), Inches(12.3), Inches(0.4),
                    subtitle_text, size=14, color=SLATE_600)


def add_footer(slide, page_num, total):
    add_textbox(slide, Inches(0.5), Inches(7.05), Inches(8), Inches(0.3),
                "InvoiceForge-AI \u00b7 Capstone 3 Demo", size=10, color=SLATE_600)
    add_textbox(slide, Inches(12.0), Inches(7.05), Inches(0.8), Inches(0.3),
                f"{page_num} / {total}", size=10, color=SLATE_600, align=PP_ALIGN.RIGHT)


def blank_slide(prs):
    layout = prs.slide_layouts[6]  # blank
    s = prs.slides.add_slide(layout)
    add_background(s)
    return s


# ----------------------------------------------------------------------
# Slide builders
# ----------------------------------------------------------------------

TOTAL_SLIDES = 18


def slide_title(prs, n):
    s = blank_slide(prs)
    # Big indigo block on left
    block = s.shapes.add_shape(MSO_SHAPE.RECTANGLE, 0, 0, Inches(4.5), Inches(7.5))
    block.fill.solid()
    block.fill.fore_color.rgb = INDIGO
    block.line.fill.background()

    add_textbox(s, Inches(0.6), Inches(2.6), Inches(3.6), Inches(1.2),
                "InvoiceForge\nAI", size=54, bold=True, color=WHITE)
    add_textbox(s, Inches(0.6), Inches(4.4), Inches(3.6), Inches(0.6),
                "Capstone Project 3", size=18, color=WHITE)

    add_textbox(s, Inches(5.2), Inches(2.4), Inches(7.6), Inches(1.0),
                "Multi-Modal Invoice \u2192 JSON", size=40, bold=True, color=SLATE_900)
    add_textbox(s, Inches(5.2), Inches(3.4), Inches(7.6), Inches(2.4),
                "Agent-orchestrated pipeline that ingests PDF / image invoices, "
                "extracts structured fields with an LLM, validates totals, "
                "auto-corrects mismatches, and returns audited JSON.",
                size=18, color=SLATE_600)
    add_textbox(s, Inches(5.2), Inches(5.9), Inches(7.6), Inches(0.4),
                "FastAPI  \u00b7  LangGraph  \u00b7  GPT-4o via LiteLLM  \u00b7  Supabase Postgres  \u00b7  React 19",
                size=14, color=INDIGO, bold=True)
    add_footer(s, n, TOTAL_SLIDES)


def slide_problem(prs, n):
    s = blank_slide(prs)
    add_header_bar(s, "Problem", "Why manual invoice processing breaks down")
    add_bullets(s, Inches(0.7), Inches(1.9), Inches(12), Inches(5),
                [
                    "Invoices arrive in dozens of layouts (PDF, scan, mobile photo).",
                    "Manual data entry is slow, error-prone, and gives zero audit trail.",
                    "Generic OCR returns text \u2014 not structured, validated data.",
                    "Teams need extraction + validation + correction + review in one flow.",
                    "Off-the-shelf SaaS is opaque and hard to extend with domain rules.",
                ], size=20)
    add_footer(s, n, TOTAL_SLIDES)


def slide_goal(prs, n):
    s = blank_slide(prs)
    add_header_bar(s, "Goal", "What InvoiceForge-AI delivers")
    add_bullets(s, Inches(0.7), Inches(1.9), Inches(12), Inches(5),
                [
                    "Upload any invoice \u2192 validated JSON in under 30 seconds.",
                    "Catch arithmetic mistakes deterministically \u2014 not via LLM.",
                    "Auto-correct using a bounded reflection loop (max 2 attempts).",
                    "Escalate to a human reviewer when confidence is low.",
                    "Persist a complete audit trail: every rule, every correction, every override.",
                ], size=20)
    add_footer(s, n, TOTAL_SLIDES)


def slide_architecture(prs, n):
    s = blank_slide(prs)
    add_header_bar(s, "High-level architecture",
                   "Browser \u2194 FastAPI \u2194 LangGraph \u2194 LiteLLM + Supabase")

    # Boxes
    def box(x, y, w, h, label, fill=WHITE, font_color=SLATE_900, bold=True):
        shp = s.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, x, y, w, h)
        shp.fill.solid()
        shp.fill.fore_color.rgb = fill
        shp.line.color.rgb = SLATE_300
        shp.line.width = Pt(1)
        tf = shp.text_frame
        tf.word_wrap = True
        tf.margin_left = Inches(0.1); tf.margin_right = Inches(0.1)
        p = tf.paragraphs[0]
        p.alignment = PP_ALIGN.CENTER
        r = p.add_run(); r.text = label
        r.font.size = Pt(14); r.font.bold = bold; r.font.color.rgb = font_color
        r.font.name = "Calibri"
        return shp

    y0 = Inches(2.2)
    box(Inches(0.6), y0, Inches(2.6), Inches(1.0), "React 19 SPA\n(localhost:5174)", fill=RGBColor(0xE0, 0xE7, 0xFF))
    box(Inches(3.6), y0, Inches(2.8), Inches(1.0), "FastAPI REST\n/api/invoices", fill=RGBColor(0xDB, 0xEA, 0xFE))
    box(Inches(6.8), y0, Inches(2.8), Inches(1.0), "LangGraph\nStateGraph", fill=RGBColor(0xFE, 0xF3, 0xC7))
    box(Inches(10.0), y0, Inches(2.8), Inches(1.0), "GPT-4o\nvia LiteLLM proxy", fill=RGBColor(0xDC, 0xFC, 0xE7))

    # Lower row
    y1 = Inches(4.0)
    box(Inches(3.6), y1, Inches(2.8), Inches(1.0), "BackgroundTasks\n(pipeline runner)", fill=RGBColor(0xFC, 0xE7, 0xF3))
    box(Inches(6.8), y1, Inches(2.8), Inches(1.0), "OCR service\n(pdfplumber \u2192 tesseract \u2192 vision)", fill=RGBColor(0xFE, 0xF3, 0xC7))
    box(Inches(10.0), y1, Inches(2.8), Inches(1.0), "Supabase Postgres\n(async SQLAlchemy)", fill=RGBColor(0xDB, 0xEA, 0xFE))

    # Connector hints
    add_textbox(s, Inches(0.6), Inches(5.6), Inches(12), Inches(1.4),
                "Frontend polls every 1.5 s; uploads return 202 immediately so heavy work "
                "runs in BackgroundTasks. All extraction state lives in Postgres.",
                size=14, color=SLATE_600)
    add_footer(s, n, TOTAL_SLIDES)


def slide_pipeline(prs, n):
    s = blank_slide(prs)
    add_header_bar(s, "The pipeline (LangGraph)",
                   "Five nodes, one conditional edge, one bounded loop")

    # Pipeline nodes as a horizontal chevron-ish flow
    nodes = [
        ("OCR", "pdfplumber\n+ tesseract\n+ vision", RGBColor(0xFE, 0xF3, 0xC7)),
        ("Extraction", "GPT-4o\n\u2192 raw JSON", RGBColor(0xDB, 0xEA, 0xFE)),
        ("Validation", "Pure Python\nrules + score", RGBColor(0xDC, 0xFC, 0xE7)),
        ("Correction", "GPT-4o\nreflection", RGBColor(0xFE, 0xE2, 0xE2)),
        ("Formatter", "Pydantic\ncoercion", RGBColor(0xE0, 0xE7, 0xFF)),
    ]
    y = Inches(2.3); w = Inches(2.3); h = Inches(1.6); gap = Inches(0.15)
    x = Inches(0.6)
    for title, sub, fill in nodes:
        shp = s.shapes.add_shape(MSO_SHAPE.CHEVRON, x, y, w, h)
        shp.fill.solid()
        shp.fill.fore_color.rgb = fill
        shp.line.color.rgb = SLATE_300
        tf = shp.text_frame
        tf.word_wrap = True
        p = tf.paragraphs[0]; p.alignment = PP_ALIGN.CENTER
        r = p.add_run(); r.text = title
        r.font.size = Pt(18); r.font.bold = True; r.font.color.rgb = SLATE_900
        p2 = tf.add_paragraph(); p2.alignment = PP_ALIGN.CENTER
        r2 = p2.add_run(); r2.text = sub
        r2.font.size = Pt(11); r2.font.color.rgb = SLATE_600
        x += w + gap

    # Loop annotation
    add_textbox(s, Inches(0.6), Inches(4.3), Inches(12), Inches(0.5),
                "Validation \u2192 Correction loop is bounded by MAX_CORRECTION_ATTEMPTS = 2.",
                size=16, bold=True, color=AMBER)

    add_bullets(s, Inches(0.6), Inches(5.0), Inches(12), Inches(2.0),
                [
                    "State is a single TypedDict (InvoiceState) passed between nodes.",
                    "Conditional edge route_after_validation() chooses: formatter / correction / formatter-give-up.",
                    "Each correction attempt logs before, after, and the LLM-stated reason.",
                ], size=14)
    add_footer(s, n, TOTAL_SLIDES)


def slide_agents_table(prs, n):
    s = blank_slide(prs)
    add_header_bar(s, "Agent responsibilities",
                   "Arithmetic in code, language in the LLM")

    rows = [
        ("Agent", "Job", "LLM?"),
        ("ocr_agent", "Text out of PDF / image", "Vision fallback only"),
        ("extraction_agent", "OCR text \u2192 canonical JSON", "GPT-4o"),
        ("validation_agent", "Required fields + line-item sums", "None (pure Python)"),
        ("correction_agent", "Fix the failing JSON", "GPT-4o (reflection)"),
        ("formatter_agent", "Coerce to Pydantic, ISO dates", "None"),
    ]
    table_shape = s.shapes.add_table(rows=len(rows), cols=3,
                                     left=Inches(0.6), top=Inches(2.0),
                                     width=Inches(12.1), height=Inches(3.5))
    table = table_shape.table
    col_widths = [Inches(2.6), Inches(6.3), Inches(3.2)]
    for i, cw in enumerate(col_widths):
        table.columns[i].width = cw

    for r, row in enumerate(rows):
        for c, val in enumerate(row):
            cell = table.cell(r, c)
            cell.text = ""
            tf = cell.text_frame
            tf.margin_left = Inches(0.1); tf.margin_right = Inches(0.1)
            p = tf.paragraphs[0]
            run = p.add_run(); run.text = val
            run.font.name = "Calibri"
            run.font.size = Pt(14)
            if r == 0:
                run.font.bold = True
                run.font.color.rgb = WHITE
                cell.fill.solid(); cell.fill.fore_color.rgb = INDIGO
            else:
                run.font.color.rgb = SLATE_900
                cell.fill.solid()
                cell.fill.fore_color.rgb = WHITE if r % 2 == 1 else SLATE_50

    add_textbox(s, Inches(0.6), Inches(5.8), Inches(12), Inches(1.0),
                "Why split this way? LLMs hallucinate addition. Deterministic Python "
                "validation is ~30 lines, 100% testable, and cheap.",
                size=14, color=SLATE_600)
    add_footer(s, n, TOTAL_SLIDES)


def slide_ocr_fallback(prs, n):
    s = blank_slide(prs)
    add_header_bar(s, "Multi-modal OCR fallback",
                   "Cheapest strategy first, vision only as a last resort")
    add_bullets(s, Inches(0.7), Inches(2.0), Inches(12), Inches(4.5),
                [
                    "1. pdfplumber  \u2014  pulls embedded text layer. Free, deterministic, instant.",
                    "2. pytesseract over pypdfium2 raster  \u2014  no Poppler dependency on Windows.",
                    "3. pytesseract over raw image  \u2014  for PNG / JPG uploads.",
                    "4. GPT-4o Vision  \u2014  final fallback for low-quality scans.",
                    "Selected strategy is persisted on the document so cost is auditable.",
                ], size=20)
    add_footer(s, n, TOTAL_SLIDES)


def slide_validation(prs, n):
    s = blank_slide(prs)
    add_header_bar(s, "Validation as code",
                   "Deterministic rules \u2192 quantitative confidence score")
    add_bullets(s, Inches(0.7), Inches(1.9), Inches(12), Inches(4),
                [
                    "Required fields: invoice_number, invoice_date, vendor_name, total.",
                    "Arithmetic (\u00b10.02 tolerance): \u03a3 line_items + tax \u2248 total; \u03a3 line_items \u2248 subtotal.",
                    "Confidence = (fields_present / 5) \u2212 0.15 \u00d7 (failed_rules); clamped to [0, 1].",
                    "Each rule outcome is persisted to if_validation_logs for full audit.",
                ], size=18)

    # Highlight callout
    cal = s.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE,
                             Inches(0.7), Inches(5.4), Inches(12), Inches(1.4))
    cal.fill.solid(); cal.fill.fore_color.rgb = RGBColor(0xFE, 0xF3, 0xC7)
    cal.line.color.rgb = AMBER; cal.line.width = Pt(1.5)
    tf = cal.text_frame; tf.word_wrap = True
    tf.margin_left = Inches(0.25); tf.margin_right = Inches(0.25)
    tf.margin_top = Inches(0.15)
    p = tf.paragraphs[0]
    r = p.add_run()
    r.text = "Why not let an LLM judge totals?"
    r.font.bold = True; r.font.size = Pt(16); r.font.color.rgb = AMBER
    p2 = tf.add_paragraph()
    r2 = p2.add_run()
    r2.text = ("Because language models are unreliable at arithmetic. Treating validation "
               "as code makes outcomes reproducible and testable.")
    r2.font.size = Pt(14); r2.font.color.rgb = SLATE_900
    add_footer(s, n, TOTAL_SLIDES)


def slide_correction(prs, n):
    s = blank_slide(prs)
    add_header_bar(s, "Self-correction loop",
                   "Bounded reflection \u2014 never an infinite retry")
    add_bullets(s, Inches(0.7), Inches(2.0), Inches(12), Inches(4.5),
                [
                    "Triggered only when is_valid == false AND attempts < MAX_CORRECTION_ATTEMPTS.",
                    "Prompt inputs: OCR text + current JSON + formatted validation errors.",
                    "Each attempt persisted in if_correction_logs (before, after, reason).",
                    "After MAX attempts, status \u2192 needs_review (not failed).",
                    "Confidence score is recomputed after every correction.",
                ], size=20)
    add_footer(s, n, TOTAL_SLIDES)


def slide_hitl(prs, n):
    s = blank_slide(prs)
    add_header_bar(s, "Human-in-the-loop", "Review is first-class, not an error path")
    add_bullets(s, Inches(0.7), Inches(2.0), Inches(12), Inches(4.5),
                [
                    "needs_review status surfaces in dashboard with an amber badge.",
                    "Two-pane editor: original file on the left, editable JSON on the right.",
                    "Reviewer enters a reason \u2014 stored on if_documents.review_reason.",
                    "reviewed_at timestamp gives full audit; original extraction stays in logs.",
                    "Status flips to completed after submit.",
                ], size=20)
    add_footer(s, n, TOTAL_SLIDES)


def slide_sequence(prs, n):
    s = blank_slide(prs)
    add_header_bar(s, "End-to-end request flow",
                   "202 + BackgroundTasks + polling = no blocking UI")
    add_bullets(s, Inches(0.7), Inches(2.0), Inches(12), Inches(4.8),
                [
                    "POST /api/invoices/upload  \u2192  202 { document_id } immediately.",
                    "Pipeline runs in FastAPI BackgroundTasks; frontend navigates to /invoices/{id}.",
                    "TanStack Query polls every 1.5 s while status \u2208 {pending, processing}.",
                    "On terminal status (completed | needs_review | failed) polling stops.",
                    "Frontend renders confidence ring, JSON tree, validation log, correction history.",
                ], size=18)
    add_footer(s, n, TOTAL_SLIDES)


def slide_datamodel(prs, n):
    s = blank_slide(prs)
    add_header_bar(s, "Data model",
                   "1 master + 1 snapshot + 2 append-only logs")

    def table_card(x, y, title, rows, header_color):
        card = s.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, x, y, Inches(5.9), Inches(2.3))
        card.fill.solid(); card.fill.fore_color.rgb = WHITE
        card.line.color.rgb = SLATE_300
        tf = card.text_frame; tf.word_wrap = True
        tf.margin_left = Inches(0.2); tf.margin_right = Inches(0.2)
        tf.margin_top = Inches(0.15)
        p = tf.paragraphs[0]
        r = p.add_run(); r.text = title
        r.font.bold = True; r.font.size = Pt(16); r.font.color.rgb = header_color
        for row in rows:
            p2 = tf.add_paragraph()
            r2 = p2.add_run(); r2.text = "  \u2022  " + row
            r2.font.size = Pt(12); r2.font.color.rgb = SLATE_900

    table_card(Inches(0.6), Inches(2.0), "if_documents (master)",
               ["id (UUID, PK)", "filename, path, mime_type",
                "status: pending | processing | completed | needs_review | failed",
                "review_reason, reviewed_at"], INDIGO)
    table_card(Inches(6.8), Inches(2.0), "if_extracted_data (1:1 latest)",
               ["json_data (JSONB) \u2014 canonical InvoiceData",
                "confidence_score (float)",
                "created_at"], EMERALD)
    table_card(Inches(0.6), Inches(4.5), "if_validation_logs (1:N append)",
               ["rule (e.g. line_items_sum_matches_total)",
                "status: passed | failed",
                "detail (text)"], AMBER)
    table_card(Inches(6.8), Inches(4.5), "if_correction_logs (1:N append)",
               ["attempt (int)",
                "before_json, after_json (JSONB)",
                "reason (LLM-stated)"], ROSE)

    add_textbox(s, Inches(0.6), Inches(6.9), Inches(12), Inches(0.3),
                "All FKs cascade on delete. Defined in backend/app/models/document.py.",
                size=12, color=SLATE_600)
    add_footer(s, n, TOTAL_SLIDES)


def slide_api(prs, n):
    s = blank_slide(prs)
    add_header_bar(s, "REST API surface", "Five endpoints, all in Swagger /docs")

    rows = [
        ("Method", "Path", "Purpose"),
        ("POST",   "/api/invoices/upload",      "Accept file, enqueue pipeline (202)"),
        ("GET",    "/api/invoices",             "List 50 most-recent (dashboard)"),
        ("GET",    "/api/invoices/{id}",        "Full detail (poll target)"),
        ("GET",    "/api/invoices/{id}/file",   "Stream original file inline"),
        ("POST",   "/api/invoices/{id}/review", "HITL override + audit reason"),
    ]
    table_shape = s.shapes.add_table(rows=len(rows), cols=3,
                                     left=Inches(0.6), top=Inches(2.0),
                                     width=Inches(12.1), height=Inches(3.6))
    table = table_shape.table
    for i, cw in enumerate([Inches(1.5), Inches(4.6), Inches(6.0)]):
        table.columns[i].width = cw
    for r, row in enumerate(rows):
        for c, val in enumerate(row):
            cell = table.cell(r, c); cell.text = ""
            p = cell.text_frame.paragraphs[0]
            run = p.add_run(); run.text = val
            run.font.name = "Calibri"; run.font.size = Pt(14)
            if r == 0:
                run.font.bold = True; run.font.color.rgb = WHITE
                cell.fill.solid(); cell.fill.fore_color.rgb = INDIGO
            else:
                run.font.color.rgb = SLATE_900
                cell.fill.solid()
                cell.fill.fore_color.rgb = WHITE if r % 2 == 1 else SLATE_50
    add_footer(s, n, TOTAL_SLIDES)


def slide_frontend(prs, n):
    s = blank_slide(prs)
    add_header_bar(s, "Frontend at a glance",
                   "React 19 + Vite + TanStack Query + Tailwind")
    add_bullets(s, Inches(0.7), Inches(2.0), Inches(12), Inches(4.8),
                [
                    "Four routes: /, /dashboard, /invoices/:id, /invoices/:id/review.",
                    "Polling via useQuery({ refetchInterval: 1500 }) \u2014 no manual setInterval.",
                    "Components: FilePreview, JsonView, StatusBadge \u2014 utility-first Tailwind.",
                    "Vite dev server proxies /api \u2192 http://localhost:8001.",
                    "Dashboard auto-refreshes every 3 s with stat cards + recent table.",
                ], size=20)
    add_footer(s, n, TOTAL_SLIDES)


def slide_tools(prs, n):
    s = blank_slide(prs)
    add_header_bar(s, "Tools & techniques scorecard",
                   "Each choice deliberately solves a capstone-rubric requirement")

    cards = [
        ("Orchestration", "LangGraph", INDIGO),
        ("LLM access", "LiteLLM proxy", INDIGO),
        ("Model", "GPT-4o (text + vision)", INDIGO),
        ("OCR chain", "pdfplumber \u2192 pytesseract \u2192 pypdfium2 \u2192 vision", EMERALD),
        ("Validation", "Pure Python rules + Pydantic", EMERALD),
        ("Backend", "FastAPI async + BackgroundTasks", AMBER),
        ("DB / ORM", "Supabase Postgres + SQLAlchemy 2.0 async + Alembic", AMBER),
        ("Frontend", "React 19 + Vite + TanStack Query + Tailwind", ROSE),
        ("Packaging", "docker-compose (2 services)", ROSE),
        ("Tests", "pytest (validation + graph routing)", ROSE),
    ]
    x = Inches(0.6); y = Inches(2.0)
    w = Inches(6.05); h = Inches(0.85)
    for i, (label, value, color) in enumerate(cards):
        col = i % 2; row = i // 2
        cx = x + col * (w + Inches(0.1))
        cy = y + row * (h + Inches(0.1))
        card = s.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, cx, cy, w, h)
        card.fill.solid(); card.fill.fore_color.rgb = WHITE
        card.line.color.rgb = SLATE_300
        tf = card.text_frame; tf.word_wrap = True
        tf.margin_left = Inches(0.2); tf.margin_top = Inches(0.1)
        p = tf.paragraphs[0]
        r = p.add_run(); r.text = label
        r.font.bold = True; r.font.size = Pt(12); r.font.color.rgb = color
        p2 = tf.add_paragraph()
        r2 = p2.add_run(); r2.text = value
        r2.font.size = Pt(14); r2.font.color.rgb = SLATE_900
    add_footer(s, n, TOTAL_SLIDES)


def slide_demo_flow(prs, n):
    s = blank_slide(prs)
    add_header_bar(s, "Live demo flow",
                   "Five scenes using files from tests-e2e/")
    add_bullets(s, Inches(0.7), Inches(2.0), Inches(12), Inches(4.8),
                [
                    "1. Happy path  \u2014  good_invoice.pdf \u2192 status pending\u2192processing\u2192completed, confidence ring.",
                    "2. Image OCR  \u2014  sample_invoice.png \u2192 ocr_strategy = tesseract-image.",
                    "3. Correction loop  \u2014  bad_invoice.pdf \u2192 before/after diff in UI.",
                    "4. HITL override  \u2014  edit JSON, submit with reason, audit visible.",
                    "5. Dashboard  \u2014  stat cards + auto-refresh of recent invoices.",
                ], size=20)
    add_footer(s, n, TOTAL_SLIDES)


def slide_next(prs, n):
    s = blank_slide(prs)
    add_header_bar(s, "What I'd add next",
                   "Production-readiness backlog")
    add_bullets(s, Inches(0.7), Inches(2.0), Inches(12), Inches(4.8),
                [
                    "Async job queue (Celery / RQ) for horizontal scale.",
                    "SSE or WebSocket stream instead of polling.",
                    "Multi-page invoice chunking + per-page confidence.",
                    "Vendor catalogue lookup for fuzzy-match correction.",
                    "Cost dashboard per OCR strategy + per LLM call.",
                    "Supabase RLS + SSO once exposed beyond the dev workstation.",
                ], size=20)
    add_footer(s, n, TOTAL_SLIDES)


def slide_qa(prs, n):
    s = blank_slide(prs)
    add_header_bar(s, "Q & A",
                   "Likely questions answered in DEMO_GUIDE.md \u00a75")
    add_bullets(s, Inches(0.7), Inches(2.0), Inches(12), Inches(4.8),
                [
                    "Why GPT-4o?  One model, text + vision. One env var to swap via LiteLLM.",
                    "How do you stop infinite correction?  MAX_CORRECTION_ATTEMPTS = 2.",
                    "How do you prevent prompt injection?  System prompt fixed; Pydantic-validated output; never eval.",
                    "Why polling, not WebSockets?  Capstone scope; clear upgrade path to SSE.",
                    "PII handling?  UUID-renamed files, private volume, never logged. RLS in prod.",
                    "Failure if Supabase down?  Upload preserved on disk; status = failed; retry-friendly.",
                ], size=16)
    add_textbox(s, Inches(0.7), Inches(6.6), Inches(12), Inches(0.5),
                "Thank you. Questions?", size=20, bold=True, color=INDIGO)
    add_footer(s, n, TOTAL_SLIDES)


# ----------------------------------------------------------------------
# Build
# ----------------------------------------------------------------------

def build():
    prs = new_deck()
    slides = [
        slide_title,        # 1
        slide_problem,      # 2
        slide_goal,         # 3
        slide_architecture, # 4
        slide_pipeline,     # 5
        slide_agents_table, # 6
        slide_ocr_fallback, # 7
        slide_validation,   # 8
        slide_correction,   # 9
        slide_hitl,         # 10
        slide_sequence,     # 11
        slide_datamodel,    # 12
        slide_api,          # 13
        slide_frontend,     # 14
        slide_tools,        # 15
        slide_demo_flow,    # 16
        slide_next,         # 17
        slide_qa,           # 18
    ]
    assert len(slides) == TOTAL_SLIDES, f"expected {TOTAL_SLIDES} slides"
    for i, builder in enumerate(slides, start=1):
        builder(prs, i)

    OUT.parent.mkdir(parents=True, exist_ok=True)
    prs.save(OUT)
    print(f"Wrote {OUT}")


if __name__ == "__main__":
    build()
