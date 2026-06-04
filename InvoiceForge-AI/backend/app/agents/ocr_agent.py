from __future__ import annotations

import logging
from pathlib import Path

from app.agents.state import InvoiceState
from app.services.ocr import extract_text

logger = logging.getLogger(__name__)


async def ocr_agent(state: InvoiceState) -> InvoiceState:
    """Run OCR on the uploaded document and populate `ocr_text`."""
    path = Path(state["file_path"])
    mime = state.get("mime_type", "application/pdf")

    text, strategy = await extract_text(path, mime)
    logger.info("OCR strategy=%s chars=%d", strategy, len(text))

    return {
        **state,
        "ocr_text": text,
        "ocr_strategy": strategy,
    }
