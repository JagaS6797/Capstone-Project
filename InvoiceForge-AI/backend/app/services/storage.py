from __future__ import annotations

import uuid
from pathlib import Path

from fastapi import UploadFile

from app.core.config import settings

ALLOWED_MIME = {
    "application/pdf",
    "image/png",
    "image/jpeg",
    "image/webp",
    "image/tiff",
}


def _ensure_upload_dir() -> Path:
    p = Path(settings.upload_dir)
    p.mkdir(parents=True, exist_ok=True)
    return p


async def save_upload(file: UploadFile) -> tuple[Path, str]:
    """Persist an uploaded file to disk and return (path, mime_type)."""
    if file.content_type not in ALLOWED_MIME:
        raise ValueError(f"Unsupported content type: {file.content_type}")

    contents = await file.read()
    max_bytes = settings.max_upload_mb * 1024 * 1024
    if len(contents) > max_bytes:
        raise ValueError(f"File exceeds {settings.max_upload_mb} MB limit")

    suffix = Path(file.filename or "upload").suffix or ""
    target = _ensure_upload_dir() / f"{uuid.uuid4().hex}{suffix}"
    target.write_bytes(contents)
    return target, file.content_type
