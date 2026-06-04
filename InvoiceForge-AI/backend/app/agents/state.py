"""Shared TypedDict state for the invoice processing LangGraph."""

from __future__ import annotations

from typing import Any, TypedDict


class ValidationIssue(TypedDict):
    rule: str
    status: str  # "passed" | "failed"
    detail: str | None


class InvoiceState(TypedDict, total=False):
    document_id: str
    file_path: str
    mime_type: str

    ocr_text: str
    ocr_strategy: str

    extracted: dict[str, Any]
    confidence: float

    validation_issues: list[ValidationIssue]
    is_valid: bool

    correction_attempts: int
    correction_history: list[dict[str, Any]]

    final_json: dict[str, Any]
    error: str | None
