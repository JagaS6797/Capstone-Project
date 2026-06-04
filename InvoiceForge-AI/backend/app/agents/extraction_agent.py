from __future__ import annotations

import json
import logging
import re

from langchain_core.messages import HumanMessage, SystemMessage

from app.agents.state import InvoiceState
from app.ai.llm import chat_llm
from app.ai.prompts import EXTRACTION_SYSTEM_PROMPT, EXTRACTION_USER_TEMPLATE

logger = logging.getLogger(__name__)

_JSON_FENCE_RE = re.compile(r"```(?:json)?\s*(.*?)```", re.DOTALL)


def _parse_json(raw: str) -> dict:
    raw = raw.strip()
    match = _JSON_FENCE_RE.search(raw)
    if match:
        raw = match.group(1).strip()
    return json.loads(raw)


async def extraction_agent(state: InvoiceState) -> InvoiceState:
    """Call the LLM to convert OCR text into structured invoice JSON."""
    ocr_text = state.get("ocr_text", "")
    if not ocr_text:
        return {**state, "extracted": {}, "error": "empty OCR text"}

    messages = [
        SystemMessage(content=EXTRACTION_SYSTEM_PROMPT),
        HumanMessage(content=EXTRACTION_USER_TEMPLATE.format(ocr_text=ocr_text)),
    ]
    response = await chat_llm.ainvoke(messages)
    raw = response.content if isinstance(response.content, str) else str(response.content)

    try:
        data = _parse_json(raw)
    except json.JSONDecodeError as e:
        logger.error("Extraction JSON parse failed: %s\nraw=%s", e, raw[:500])
        return {**state, "extracted": {}, "error": f"json parse error: {e}"}

    return {**state, "extracted": data, "error": None}
