"""Audit logging service for security monitoring."""

from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from app.models import AuditLog


async def log_event(
    db: AsyncSession,
    event_type: str,
    event_category: str,
    severity: str = "info",
    user_id: UUID | None = None,
    ip_address: str | None = None,
    user_agent: str | None = None,
    resource_type: str | None = None,
    resource_id: str | None = None,
    details: dict | None = None,
    mode: str = "secure",
) -> AuditLog:
    """
    Record a security-relevant event to the audit log.

    Categories: auth, api, file, admin, ai, agent, mcp
    Severities: info, warning, error, critical
    """
    log_entry = AuditLog(
        user_id=user_id,
        event_type=event_type,
        event_category=event_category,
        severity=severity,
        ip_address=ip_address,
        user_agent=user_agent,
        resource_type=resource_type,
        resource_id=resource_id,
        details=details or {},
        mode=mode,
    )
    db.add(log_entry)
    await db.flush()
    return log_entry
