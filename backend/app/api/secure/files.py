"""Secure file upload, storage, and preview."""

import os
import uuid
from pathlib import Path

import aiofiles
from fastapi import APIRouter, Depends, File, HTTPException, Request, UploadFile, status
from fastapi.responses import FileResponse
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import get_settings
from app.database import get_db
from app.models import FileRecord, User
from app.schemas import FileResponse as FileResponseSchema
from app.schemas import MessageResponse
from app.security.deps import get_client_ip, get_current_user
from app.services.audit import log_event

router = APIRouter(prefix="/files", tags=["Secure Files"])
settings = get_settings()

ALLOWED_EXTENSIONS = {".jpg", ".jpeg", ".png", ".gif", ".pdf", ".txt"}


def _validate_file(filename: str, content_type: str, size: int) -> None:
    """Validate file type, extension, and size."""
    ext = Path(filename).suffix.lower()
    if ext not in ALLOWED_EXTENSIONS:
        raise HTTPException(status_code=400, detail=f"Extension {ext} not allowed")
    if content_type not in settings.allowed_mime_types_list:
        raise HTTPException(status_code=400, detail=f"MIME type {content_type} not allowed")
    if size > settings.max_upload_bytes:
        raise HTTPException(status_code=400, detail="File too large")


def _safe_filename(original: str) -> str:
    """Generate UUID-based filename to prevent path traversal."""
    ext = Path(original).suffix.lower()
    return f"{uuid.uuid4()}{ext}"


@router.post("/upload", response_model=FileResponseSchema, status_code=201)
async def upload_file(
    request: Request,
    file: UploadFile = File(...),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """
    Secure file upload:
    - Validates MIME type and extension
    - Renames to UUID (prevents path traversal)
    - Stores outside web root
    - Enforces size limits
    """
    content = await file.read()
    _validate_file(file.filename or "unknown", file.content_type or "", len(content))

    upload_dir = Path(settings.upload_dir)
    upload_dir.mkdir(parents=True, exist_ok=True)

    safe_name = _safe_filename(file.filename or "file")
    storage_path = upload_dir / safe_name

    async with aiofiles.open(storage_path, "wb") as f:
        await f.write(content)

    record = FileRecord(
        user_id=current_user.id,
        filename=safe_name,
        original_filename=file.filename or "unknown",
        mime_type=file.content_type or "application/octet-stream",
        size_bytes=len(content),
        storage_path=str(storage_path),
        is_training=False,
    )
    db.add(record)
    await db.flush()

    await log_event(
        db,
        event_type="file_uploaded",
        event_category="file",
        user_id=current_user.id,
        ip_address=get_client_ip(request),
        resource_type="file",
        resource_id=str(record.id),
        details={"filename": file.filename, "size": len(content)},
    )

    return record


@router.get("", response_model=list[FileResponseSchema])
async def list_files(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(
        select(FileRecord).where(
            FileRecord.user_id == current_user.id,
            FileRecord.is_training == False,
        )
    )
    return result.scalars().all()


@router.get("/{file_id}/download")
async def download_file(
    file_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Download with ownership check."""
    result = await db.execute(select(FileRecord).where(FileRecord.id == file_id))
    record = result.scalar_one_or_none()
    if not record:
        raise HTTPException(status_code=404, detail="File not found")
    if record.user_id != current_user.id and current_user.role != "admin":
        raise HTTPException(status_code=403, detail="Access denied")

    path = Path(record.storage_path)
    if not path.exists():
        raise HTTPException(status_code=404, detail="File missing from storage")

    return FileResponse(
        path=path,
        filename=record.original_filename,
        media_type=record.mime_type,
    )


@router.get("/{file_id}/preview")
async def preview_file(
    file_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Preview text/image files with ownership check."""
    result = await db.execute(select(FileRecord).where(FileRecord.id == file_id))
    record = result.scalar_one_or_none()
    if not record:
        raise HTTPException(status_code=404, detail="File not found")
    if record.user_id != current_user.id:
        raise HTTPException(status_code=403, detail="Access denied")

    path = Path(record.storage_path)
    if record.mime_type.startswith("text/"):
        async with aiofiles.open(path, "r", encoding="utf-8", errors="replace") as f:
            content = await f.read(10000)
        return {"type": "text", "content": content, "filename": record.original_filename}

    return {"type": "binary", "message": "Use download endpoint for binary files"}


@router.delete("/{file_id}", response_model=MessageResponse)
async def delete_file(
    file_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(select(FileRecord).where(FileRecord.id == file_id))
    record = result.scalar_one_or_none()
    if not record:
        raise HTTPException(status_code=404, detail="File not found")
    if record.user_id != current_user.id:
        raise HTTPException(status_code=403, detail="Access denied")

    path = Path(record.storage_path)
    if path.exists():
        os.remove(path)
    await db.delete(record)
    return MessageResponse(message="File deleted")
