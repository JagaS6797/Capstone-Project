from __future__ import annotations

from datetime import date, datetime
from typing import Any

from app.agents.state import InvoiceState
from app.schemas.invoice import InvoiceData


def _json_safe(obj: Any) -> Any:
    if isinstance(obj, (date, datetime)):
        return obj.isoformat()
    if isinstance(obj, dict):
        return {k: _json_safe(v) for k, v in obj.items()}
    if isinstance(obj, list):
        return [_json_safe(v) for v in obj]
    return obj


async def formatter_agent(state: InvoiceState) -> InvoiceState:
    """Coerce extracted dict into the canonical Pydantic schema."""
    raw = state.get("extracted") or {}
    try:
        model = InvoiceData.model_validate(raw)
        final = _json_safe(model.model_dump())
    except Exception:  # noqa: BLE001
        # If coercion fails, persist the raw payload so the user still sees something.
        final = _json_safe(raw)

    return {**state, "final_json": final}
