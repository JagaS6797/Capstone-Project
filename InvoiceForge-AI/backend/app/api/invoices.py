from __future__ import annotations

import logging
from datetime import datetime, timezone
from pathlib import Path
from uuid import UUID

from fastapi import APIRouter, BackgroundTasks, Depends, File, HTTPException, UploadFile
from fastapi.responses import FileResponse
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.session import SessionLocal, get_session
from app.models.document import Document, ExtractedData
from app.schemas.invoice import (
    InvoiceDetail,
    InvoiceSummary,
    InvoiceUploadResponse,
    ReviewOverride,
)
from app.services.pipeline import load_document_detail, process_document
from app.services.storage import save_upload

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/api/invoices", tags=["invoices"])


async def _run_pipeline_bg(document_id: UUID) -> None:
    async with SessionLocal() as session:
        try:
            await process_document(session, document_id)
        except Exception:  # noqa: BLE001
            logger.exception("Background pipeline crashed for %s", document_id)


@router.post("/upload", response_model=InvoiceUploadResponse)
async def upload_invoice(
    background: BackgroundTasks,
    file: UploadFile = File(...),
    session: AsyncSession = Depends(get_session),
) -> InvoiceUploadResponse:
    try:
        path, mime = await save_upload(file)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e)) from e

    doc = Document(
        filename=file.filename or path.name,
        path=str(path),
        mime_type=mime,
        status="pending",
    )
    session.add(doc)
    await session.commit()
    await session.refresh(doc)

    background.add_task(_run_pipeline_bg, doc.id)
    return InvoiceUploadResponse(document_id=doc.id, status=doc.status, filename=doc.filename)


@router.get("", response_model=list[InvoiceSummary])
async def list_invoices(session: AsyncSession = Depends(get_session)) -> list[InvoiceSummary]:
    stmt = select(Document).order_by(Document.uploaded_at.desc()).limit(50)
    result = await session.execute(stmt)
    docs = result.scalars().all()
    summaries: list[InvoiceSummary] = []
    for d in docs:
        # confidence lives on ExtractedData; fetch lazily if present
        conf = None
        ed = await session.execute(
            select(ExtractedData.confidence_score).where(ExtractedData.document_id == d.id)
        )
        row = ed.first()
        if row:
            conf = row[0]
        summaries.append(
            InvoiceSummary(
                id=d.id,
                filename=d.filename,
                status=d.status,
                uploaded_at=d.uploaded_at,
                confidence_score=conf,
            )
        )
    return summaries


@router.get("/{document_id}", response_model=InvoiceDetail)
async def get_invoice(
    document_id: UUID, session: AsyncSession = Depends(get_session)
) -> InvoiceDetail:
    doc = await load_document_detail(session, document_id)
    if doc is None:
        raise HTTPException(status_code=404, detail="Document not found")

    return InvoiceDetail(
        id=doc.id,
        filename=doc.filename,
        status=doc.status,
        error=doc.error,
        uploaded_at=doc.uploaded_at,
        confidence_score=doc.extracted.confidence_score if doc.extracted else None,
        data=doc.extracted.json_data if doc.extracted else None,
        review_reason=doc.review_reason,
        reviewed_at=doc.reviewed_at,
        validations=[
            {"rule": v.rule, "status": v.status, "detail": v.detail, "created_at": v.created_at}
            for v in doc.validations
        ],
        corrections=[
            {
                "attempt": c.attempt,
                "reason": c.reason,
                "before_json": c.before_json,
                "after_json": c.after_json,
                "created_at": c.created_at,
            }
            for c in doc.corrections
        ],
    )


@router.get("/{document_id}/file")
async def get_invoice_file(
    document_id: UUID, session: AsyncSession = Depends(get_session)
):
    """Stream the original uploaded document for preview."""
    doc = await session.get(Document, document_id)
    if doc is None:
        raise HTTPException(status_code=404, detail="Document not found")
    p = Path(doc.path)
    if not p.exists():
        raise HTTPException(status_code=404, detail="File missing on disk")
    return FileResponse(
        p,
        media_type=doc.mime_type,
        headers={"Content-Disposition": f'inline; filename="{doc.filename}"'},
    )


@router.post("/{document_id}/review", response_model=InvoiceDetail)
async def review_invoice(
    document_id: UUID,
    payload: ReviewOverride,
    session: AsyncSession = Depends(get_session),
) -> InvoiceDetail:
    """Human-in-the-loop override: replace extracted JSON and mark completed."""
    doc = await load_document_detail(session, document_id)
    if doc is None:
        raise HTTPException(status_code=404, detail="Document not found")

    if doc.extracted is None:
        doc.extracted = ExtractedData(document_id=doc.id, json_data=payload.data)
        session.add(doc.extracted)
    else:
        doc.extracted.json_data = payload.data

    doc.review_reason = payload.reason
    doc.reviewed_at = datetime.now(timezone.utc)
    doc.status = "completed"
    doc.error = None
    await session.commit()

    return await get_invoice(document_id, session)
