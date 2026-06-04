from datetime import date as date_t
from datetime import datetime
from typing import Any
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


class LineItem(BaseModel):
    description: str
    quantity: float = 1.0
    unit_price: float = 0.0
    amount: float


class InvoiceData(BaseModel):
    """Canonical extracted invoice schema."""

    invoice_number: str | None = None
    invoice_date: date_t | None = None
    due_date: date_t | None = None
    vendor_name: str | None = None
    vendor_address: str | None = None
    customer_name: str | None = None
    customer_address: str | None = None
    currency: str = "USD"
    subtotal: float | None = None
    tax: float | None = None
    total: float | None = None
    line_items: list[LineItem] = Field(default_factory=list)
    notes: str | None = None


class InvoiceUploadResponse(BaseModel):
    document_id: UUID
    status: str
    filename: str


class ValidationLogOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    rule: str
    status: str
    detail: str | None = None
    created_at: datetime


class CorrectionLogOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    attempt: int
    reason: str | None = None
    before_json: dict[str, Any]
    after_json: dict[str, Any]
    created_at: datetime


class InvoiceDetail(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: UUID
    filename: str
    status: str
    error: str | None = None
    uploaded_at: datetime
    confidence_score: float | None = None
    data: dict[str, Any] | None = None
    review_reason: str | None = None
    reviewed_at: datetime | None = None
    validations: list[ValidationLogOut] = Field(default_factory=list)
    corrections: list[CorrectionLogOut] = Field(default_factory=list)


class InvoiceSummary(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: UUID
    filename: str
    status: str
    uploaded_at: datetime
    confidence_score: float | None = None


class ReviewOverride(BaseModel):
    """Human-in-the-loop override payload."""

    data: dict[str, Any]
    reason: str | None = None
