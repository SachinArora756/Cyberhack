"""Security monitoring and audit log dashboard."""

from datetime import UTC, datetime, timedelta

from fastapi import APIRouter, Depends, Query
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.models import AuditLog, User
from app.schemas import AuditLogResponse, SecurityDashboardStats
from app.security.deps import require_admin

router = APIRouter(prefix="/monitoring", tags=["Security Monitoring"])


@router.get("/dashboard", response_model=SecurityDashboardStats)
async def security_dashboard(
    admin: User = Depends(require_admin),
    db: AsyncSession = Depends(get_db),
):
    """Security dashboard with aggregated metrics."""
    since_24h = datetime.now(UTC) - timedelta(hours=24)

    total = (await db.execute(select(func.count()).select_from(AuditLog))).scalar() or 0

    auth_failures = (
        await db.execute(
            select(func.count()).select_from(AuditLog).where(
                AuditLog.event_type == "login_failed",
                AuditLog.created_at >= since_24h,
            )
        )
    ).scalar() or 0

    api_errors = (
        await db.execute(
            select(func.count()).select_from(AuditLog).where(
                AuditLog.severity == "error",
                AuditLog.created_at >= since_24h,
            )
        )
    ).scalar() or 0

    alerts = (
        await db.execute(
            select(func.count()).select_from(AuditLog).where(
                AuditLog.severity.in_(["critical", "warning"]),
                AuditLog.created_at >= since_24h,
            )
        )
    ).scalar() or 0

    severity_counts = {}
    for sev in ["info", "warning", "error", "critical"]:
        count = (
            await db.execute(
                select(func.count()).select_from(AuditLog).where(AuditLog.severity == sev)
            )
        ).scalar() or 0
        severity_counts[sev] = count

    recent_result = await db.execute(
        select(AuditLog).order_by(AuditLog.created_at.desc()).limit(20)
    )
    recent = recent_result.scalars().all()

    return SecurityDashboardStats(
        total_events=total,
        auth_failures_24h=auth_failures,
        api_errors_24h=api_errors,
        security_alerts_24h=alerts,
        events_by_severity=severity_counts,
        recent_events=recent,
    )


@router.get("/logs", response_model=list[AuditLogResponse])
async def list_audit_logs(
    skip: int = 0,
    limit: int = Query(default=50, le=200),
    severity: str | None = None,
    category: str | None = None,
    admin: User = Depends(require_admin),
    db: AsyncSession = Depends(get_db),
):
    query = select(AuditLog).order_by(AuditLog.created_at.desc())
    if severity:
        query = query.where(AuditLog.severity == severity)
    if category:
        query = query.where(AuditLog.event_category == category)

    result = await db.execute(query.offset(skip).limit(limit))
    return result.scalars().all()
