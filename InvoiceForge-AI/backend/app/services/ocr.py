"""OCR service with multi-strategy fallback.

Strategy order:
1. pdfplumber for text-based PDFs (cheapest, fastest, deterministic).
2. pytesseract on rasterised pages / images (free, local).
3. GPT-4o vision via LiteLLM (highest quality, paid) — final fallback.
"""

from __future__ import annotations

import asyncio
import base64
import logging
from io import BytesIO
from pathlib import Path

import pdfplumber
import pytesseract
from pdf2image import convert_from_path
from PIL import Image

from app.ai.llm import vision_client
from app.core.config import settings

logger = logging.getLogger(__name__)

if settings.tesseract_cmd:
    pytesseract.pytesseract.tesseract_cmd = settings.tesseract_cmd

MIN_TEXT_CHARS = 40  # below this we consider the layer empty / image-only


def _extract_with_pdfplumber(path: Path) -> str:
    chunks: list[str] = []
    with pdfplumber.open(path) as pdf:
        for page in pdf.pages:
            text = page.extract_text() or ""
            if text.strip():
                chunks.append(text)
    return "\n".join(chunks).strip()


def _extract_with_tesseract_pdf(path: Path) -> str:
    images = _rasterise_pdf(path, max_pages=10, dpi=300)
    return "\n".join(pytesseract.image_to_string(img) for img in images).strip()


def _extract_with_tesseract_image(path: Path) -> str:
    with Image.open(path) as img:
        return pytesseract.image_to_string(img).strip()


def _rasterise_pdf(path: Path, max_pages: int = 3, dpi: int = 200) -> list[Image.Image]:
    """Rasterise PDF pages. Try Poppler first, fall back to pypdfium2 (no system deps)."""
    try:
        kwargs: dict = {}
        if settings.poppler_path:
            kwargs["poppler_path"] = settings.poppler_path
        return convert_from_path(str(path), dpi=dpi, first_page=1, last_page=max_pages, **kwargs)
    except Exception as e:  # noqa: BLE001
        logger.info("Poppler unavailable (%s); using pypdfium2", e)
        import pypdfium2 as pdfium

        pdf = pdfium.PdfDocument(str(path))
        scale = dpi / 72
        out: list[Image.Image] = []
        for i in range(min(len(pdf), max_pages)):
            page = pdf[i]
            out.append(page.render(scale=scale).to_pil())
        return out


async def _extract_with_vision(path: Path, mime_type: str) -> str:
    """Send the document to a vision-capable LLM and ask it to return raw text."""
    if path.suffix.lower() == ".pdf":
        images = await asyncio.to_thread(_rasterise_pdf, path, 3, 200)
        b64_parts = []
        for img in images:
            buf = BytesIO()
            img.save(buf, format="PNG")
            b64_parts.append(base64.b64encode(buf.getvalue()).decode())
        image_payloads = [
            {"type": "image_url", "image_url": {"url": f"data:image/png;base64,{b}"}}
            for b in b64_parts
        ]
    else:
        b64 = base64.b64encode(path.read_bytes()).decode()
        image_payloads = [
            {"type": "image_url", "image_url": {"url": f"data:{mime_type};base64,{b64}"}}
        ]

    response = await vision_client.chat.completions.create(
        model=settings.vision_model,
        messages=[
            {
                "role": "system",
                "content": (
                    "You are an OCR engine. Transcribe ALL visible text from the "
                    "invoice image(s) preserving line structure. Do not summarise."
                ),
            },
            {
                "role": "user",
                "content": [
                    {"type": "text", "text": "Transcribe this invoice."},
                    *image_payloads,
                ],
            },
        ],
        temperature=0,
    )
    return (response.choices[0].message.content or "").strip()


async def extract_text(path: Path, mime_type: str) -> tuple[str, str]:
    """Return (text, strategy_used)."""
    path = Path(path)
    suffix = path.suffix.lower()

    if suffix == ".pdf":
        try:
            text = await asyncio.to_thread(_extract_with_pdfplumber, path)
            if len(text) >= MIN_TEXT_CHARS:
                return text, "pdfplumber"
        except Exception as e:  # noqa: BLE001
            logger.warning("pdfplumber failed: %s", e)

        try:
            text = await asyncio.to_thread(_extract_with_tesseract_pdf, path)
            if len(text) >= MIN_TEXT_CHARS:
                return text, "tesseract-pdf"
        except Exception as e:  # noqa: BLE001
            logger.warning("tesseract-pdf failed: %s", e)

    elif suffix in {".png", ".jpg", ".jpeg", ".webp", ".tif", ".tiff", ".bmp"}:
        try:
            text = await asyncio.to_thread(_extract_with_tesseract_image, path)
            if len(text) >= MIN_TEXT_CHARS:
                return text, "tesseract-image"
        except Exception as e:  # noqa: BLE001
            logger.warning("tesseract-image failed: %s", e)

    # Final fallback: LLM vision
    logger.info("Falling back to LLM vision OCR for %s", path.name)
    text = await _extract_with_vision(path, mime_type)
    return text, "llm-vision"
