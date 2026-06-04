from __future__ import annotations

import json
import logging
import re

from langchain_core.messages import HumanMessage, SystemMessage

from app.agents.state import InvoiceState
from app.ai.llm import chat_llm
from app.ai.prompts import CORRECTION_SYSTEM_PROMPT, CORRECTION_USER_TEMPLATE

logger = logging.getLogger(__name__)
_JSON_FENCE_RE = re.compile(r"```(?:json)?\s*(.*?)```", re.DOTALL)


def _parse_json(raw: str) -> dict:
    raw = raw.strip()
    match = _JSON_FENCE_RE.search(raw)
    if match:
        raw = match.group(1).strip()
    return json.loads(raw)


async def correction_agent(state: InvoiceState) -> InvoiceState:
    current = state.get("extracted") or {}
    issues = [i for i in (state.get("validation_issues") or []) if i["status"] == "failed"]
    errors_text = "\n".join(f"- {i['rule']}: {i['detail']}" for i in issues)

    messages = [
        SystemMessage(content=CORRECTION_SYSTEM_PROMPT),
        HumanMessage(
            content=CORRECTION_USER_TEMPLATE.format(
                ocr_text=state.get("ocr_text", ""),
                current_json=json.dumps(current, indent=2, default=str),
                errors=errors_text,
            )
        ),
    ]
    response = await chat_llm.ainvoke(messages)
    raw = response.content if isinstance(response.content, str) else str(response.content)

    try:
        corrected = _parse_json(raw)
    except json.JSONDecodeError as e:
        logger.error("Correction JSON parse failed: %s", e)
        return {**state, "error": f"correction parse error: {e}"}

    attempts = state.get("correction_attempts", 0) + 1
    history = list(state.get("correction_history") or [])
    history.append(
        {
            "attempt": attempts,
            "before": current,
            "after": corrected,
            "reason": errors_text or "validation failures",
        }
    )

    logger.info("Correction attempt %d applied", attempts)
    return {
        **state,
        "extracted": corrected,
        "correction_attempts": attempts,
        "correction_history": history,
    }
