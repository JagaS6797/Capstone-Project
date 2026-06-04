"""Deterministic validation rules + per-field confidence scoring."""

from __future__ import annotations

import logging
from typing import Any

from app.agents.state import InvoiceState, ValidationIssue

logger = logging.getLogger(__name__)

TOLERANCE = 0.02  # 2 cents


def _present(value: Any) -> bool:
    return value not in (None, "", [], {})


def _sum_line_items(items: list[dict]) -> float:
    return round(sum(float(it.get("amount") or 0) for it in items or []), 2)


def _confidence(data: dict, issues: list[ValidationIssue]) -> float:
    required = [
        "invoice_number",
        "invoice_date",
        "vendor_name",
        "total",
        "line_items",
    ]
    present = sum(1 for k in required if _present(data.get(k)))
    base = present / len(required)
    penalty = 0.15 * sum(1 for i in issues if i["status"] == "failed")
    return round(max(0.0, min(1.0, base - penalty)), 3)


def _check(data: dict) -> list[ValidationIssue]:
    issues: list[ValidationIssue] = []

    for field in ("invoice_number", "invoice_date", "vendor_name", "total"):
        ok = _present(data.get(field))
        issues.append(
            {
                "rule": f"required:{field}",
                "status": "passed" if ok else "failed",
                "detail": None if ok else f"{field} is missing",
            }
        )

    line_items = data.get("line_items") or []
    total = data.get("total")
    if line_items and total is not None:
        line_sum = _sum_line_items(line_items)
        tax = float(data.get("tax") or 0)
        expected_with_tax = round(line_sum + tax, 2)
        diff = abs(expected_with_tax - float(total))
        ok = diff <= TOLERANCE
        issues.append(
            {
                "rule": "line_items_sum_matches_total",
                "status": "passed" if ok else "failed",
                "detail": (
                    None
                    if ok
                    else f"sum(line_items)+tax={expected_with_tax} but total={total}"
                ),
            }
        )

    subtotal = data.get("subtotal")
    if subtotal is not None and line_items:
        line_sum = _sum_line_items(line_items)
        ok = abs(line_sum - float(subtotal)) <= TOLERANCE
        issues.append(
            {
                "rule": "line_items_sum_matches_subtotal",
                "status": "passed" if ok else "failed",
                "detail": (
                    None if ok else f"sum(line_items)={line_sum} but subtotal={subtotal}"
                ),
            }
        )

    return issues


async def validation_agent(state: InvoiceState) -> InvoiceState:
    data = state.get("extracted") or {}
    issues = _check(data)
    is_valid = all(i["status"] == "passed" for i in issues)
    confidence = _confidence(data, issues)

    logger.info(
        "Validation: valid=%s issues=%d confidence=%.2f",
        is_valid,
        sum(1 for i in issues if i["status"] == "failed"),
        confidence,
    )

    return {
        **state,
        "validation_issues": issues,
        "is_valid": is_valid,
        "confidence": confidence,
    }


def route_after_validation(state: InvoiceState) -> str:
    """Conditional edge — loop into correction if invalid & attempts left."""
    from app.core.config import settings

    if state.get("is_valid"):
        return "formatter"

    attempts = state.get("correction_attempts", 0)
    if attempts >= settings.max_correction_attempts:
        return "formatter"  # give up, persist whatever we have

    return "correction"
