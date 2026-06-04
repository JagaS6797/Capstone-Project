"""Validation agent unit tests (pure logic, no LLM)."""

import pytest

from app.agents.validation_agent import validation_agent


@pytest.mark.asyncio
async def test_valid_invoice_passes():
    state = {
        "extracted": {
            "invoice_number": "INV-001",
            "invoice_date": "2026-01-15",
            "vendor_name": "Acme Corp",
            "subtotal": 100.0,
            "tax": 10.0,
            "total": 110.0,
            "line_items": [
                {"description": "Widget", "quantity": 2, "unit_price": 50, "amount": 100.0},
            ],
        }
    }
    out = await validation_agent(state)
    assert out["is_valid"] is True
    assert out["confidence"] > 0.8


@pytest.mark.asyncio
async def test_mismatched_total_fails():
    state = {
        "extracted": {
            "invoice_number": "INV-002",
            "invoice_date": "2026-01-15",
            "vendor_name": "Acme Corp",
            "tax": 0,
            "total": 999.99,
            "line_items": [
                {"description": "A", "quantity": 1, "unit_price": 10, "amount": 10.0},
            ],
        }
    }
    out = await validation_agent(state)
    assert out["is_valid"] is False
    assert any(i["rule"] == "line_items_sum_matches_total" for i in out["validation_issues"])


@pytest.mark.asyncio
async def test_missing_required_fields_fail():
    state = {"extracted": {"line_items": []}}
    out = await validation_agent(state)
    failed = {i["rule"] for i in out["validation_issues"] if i["status"] == "failed"}
    assert "required:invoice_number" in failed
    assert "required:vendor_name" in failed
    assert "required:total" in failed
