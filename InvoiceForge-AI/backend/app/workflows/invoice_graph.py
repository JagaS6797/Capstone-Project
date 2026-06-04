"""LangGraph StateGraph wiring the invoice processing pipeline.

    ocr -> extraction -> validation --(valid)--> formatter -> END
                              |
                              +--(invalid & attempts<max)--> correction -> validation
"""

from __future__ import annotations

from langgraph.graph import END, StateGraph

from app.agents import (
    correction_agent,
    extraction_agent,
    formatter_agent,
    ocr_agent,
    route_after_validation,
    validation_agent,
)
from app.agents.state import InvoiceState


def build_invoice_graph():
    graph = StateGraph(InvoiceState)

    graph.add_node("ocr", ocr_agent)
    graph.add_node("extraction", extraction_agent)
    graph.add_node("validation", validation_agent)
    graph.add_node("correction", correction_agent)
    graph.add_node("formatter", formatter_agent)

    graph.set_entry_point("ocr")
    graph.add_edge("ocr", "extraction")
    graph.add_edge("extraction", "validation")
    graph.add_conditional_edges(
        "validation",
        route_after_validation,
        {"formatter": "formatter", "correction": "correction"},
    )
    graph.add_edge("correction", "validation")
    graph.add_edge("formatter", END)

    return graph.compile()


invoice_graph = build_invoice_graph()
