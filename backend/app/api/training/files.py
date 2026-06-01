"""
TRAINING MODE - Vulnerable file upload endpoints.
Demonstrates: path traversal, unrestricted upload, IDOR download.
"""

import uuid
from pathlib import Path

import aiofiles
from fastapi import APIRouter, Depends, File, HTTPException, UploadFile
from fastapi.responses import FileResponse
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import get_settings
from app.database import get_db
from app.models import FileRecord

router = APIRouter(prefix="/files", tags=["Training Files - VULNERABLE"])
settings = get_settings()


@router.post("/upload")
async def vulnerable_upload(
    file: UploadFile = File(...),
    filename: str | None = None,
    user_id: str | None = None,
    db: AsyncSession = Depends(get_db),
):
    """
    VULNERABLE file upload:
    - Accepts user-controlled filename (path traversal: ../../etc/passwd)
    - No MIME validation
    - No size limits
    - Allows executable extensions
    """
    upload_dir = Path(settings.training_upload_dir)
    upload_dir.mkdir(parents=True, exist_ok=True)

    # VULNERABLE: user controls filename
    target_name = filename or file.filename or "upload"
    storage_path = upload_dir / target_name

    content = await file.read()
    async with aiofiles.open(storage_path, "wb") as f:
        await f.write(content)

    from uuid import UUID
    record = FileRecord(
        user_id=UUID(user_id) if user_id else uuid.uuid4(),
        filename=target_name,
        original_filename=file.filename or target_name,
        mime_type=file.content_type or "unknown",
        size_bytes=len(content),
        storage_path=str(storage_path.resolve()),
        is_training=True,
    )
    db.add(record)
    await db.flush()

    return {
        "id": str(record.id),
        "path": str(storage_path),
        "vulnerabilities": ["path_traversal", "unrestricted_upload", "no_auth"],
    }


@router.get("/download/{file_id}")
async def vulnerable_download(file_id: uuid.UUID, db: AsyncSession = Depends(get_db)):
    """VULNERABLE IDOR: Download any file without auth."""
    result = await db.execute(select(FileRecord).where(FileRecord.id == file_id))
    record = result.scalar_one_or_none()
    if not record:
        raise HTTPException(status_code=404, detail="Not found")
    return FileResponse(path=record.storage_path, filename=record.original_filename)


@router.get("/read")
async def path_traversal_demo(path: str):
    """
    VULNERABLE: Direct path parameter reads any file.
    Try: ../../../etc/passwd (Linux) or ..\\..\\..\\windows\\win.ini
    """
    try:
        async with aiofiles.open(path, "r", errors="replace") as f:
            content = await f.read(5000)
        return {"path": path, "content": content, "vulnerability": "path_traversal"}
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))
