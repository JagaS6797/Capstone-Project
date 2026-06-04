"""Smoke test that the LangGraph compiles and routes correctly."""

import pytest

from app.agents.validation_agent import route_after_validation


def test_routes_to_formatter_when_valid():
    state = {"is_valid": True, "correction_attempts": 0}
    assert route_after_validation(state) == "formatter"


def test_routes_to_correction_when_invalid_and_attempts_left():
    state = {"is_valid": False, "correction_attempts": 0}
    assert route_after_validation(state) == "correction"


def test_routes_to_formatter_when_max_attempts_reached(monkeypatch):
    from app.core import config

    monkeypatch.setattr(config.settings, "max_correction_attempts", 2)
    state = {"is_valid": False, "correction_attempts": 2}
    assert route_after_validation(state) == "formatter"


def test_graph_compiles():
    from app.workflows.invoice_graph import build_invoice_graph

    graph = build_invoice_graph()
    assert graph is not None
