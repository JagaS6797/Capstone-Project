"""Service that runs the LangGraph and persists results."""

from __future__ import annotations

import logging
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.agents.state import InvoiceState
from app.models.document import CorrectionLog, Document, ExtractedData, ValidationLog
from app.workflows.invoice_graph import invoice_graph

logger = logging.getLogger(__name__)


async def process_document(session: AsyncSession, document_id: UUID) -> None:
    """Run the full pipeline for a document and persist results."""
    doc = await session.get(Document, document_id)
    if doc is None:
        logger.warning("Document %s not found", document_id)
        return

    doc.status = "processing"
    await session.commit()

    initial: InvoiceState = {
        "document_id": str(doc.id),
        "file_path": doc.path,
        "mime_type": doc.mime_type,
        "correction_attempts": 0,
        "correction_history": [],
    }

    try:
        final_state: InvoiceState = await invoice_graph.ainvoke(initial)
    except Exception as e:  # noqa: BLE001
        logger.exception("Pipeline failed for %s", document_id)
        doc.status = "failed"
        doc.error = str(e)
        await session.commit()
        return

    # Persist extracted data
    extracted = ExtractedData(
        document_id=doc.id,
        json_data=final_state.get("final_json") or {},
        confidence_score=final_state.get("confidence"),
    )
    session.add(extracted)

    for issue in final_state.get("validation_issues") or []:
        session.add(
            ValidationLog(
                document_id=doc.id,
                rule=issue["rule"],
                status=issue["status"],
                detail=issue.get("detail"),
            )
        )

    for entry in final_state.get("correction_history") or []:
        session.add(
            CorrectionLog(
                document_id=doc.id,
                attempt=entry["attempt"],
                before_json=entry["before"],
                after_json=entry["after"],
                reason=entry.get("reason"),
            )
        )

    doc.status = "completed" if final_state.get("is_valid") else "needs_review"
    doc.error = final_state.get("error")
    await session.commit()


async def load_document_detail(session: AsyncSession, document_id: UUID) -> Document | None:
    stmt = (
        select(Document)
        .where(Document.id == document_id)
        .options(
            selectinload(Document.extracted),
            selectinload(Document.validations),
            selectinload(Document.corrections),
        )
    )
    result = await session.execute(stmt)
    return result.scalar_one_or_none()
