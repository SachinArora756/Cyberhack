"""Secure admin API endpoints."""

from fastapi import APIRouter, Depends
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.models import AuditLog, FileRecord, Note, User
from app.security.deps import require_admin

router = APIRouter(prefix="/admin", tags=["Secure Admin"])


@router.get("/stats")
async def admin_stats(
    admin: User = Depends(require_admin),
    db: AsyncSession = Depends(get_db),
):
    """Platform statistics - admin only."""
    users = (await db.execute(select(func.count()).select_from(User))).scalar()
    notes = (await db.execute(select(func.count()).select_from(Note))).scalar()
    files = (await db.execute(select(func.count()).select_from(FileRecord))).scalar()
    logs = (await db.execute(select(func.count()).select_from(AuditLog))).scalar()

    return {
        "users": users,
        "notes": notes,
        "files": files,
        "audit_logs": logs,
    }


@router.get("/health")
async def admin_health(admin: User = Depends(require_admin)):
    return {"status": "healthy", "mode": "secure"}
