"""Secure user management and admin endpoints."""

from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Request, status
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.models import User
from app.schemas import AdminUserList, MessageResponse, RoleUpdate, UserResponse, UserUpdate
from app.security.deps import get_client_ip, get_current_user, require_admin
from app.services.audit import log_event

router = APIRouter(prefix="/users", tags=["Secure Users"])


@router.get("/profile", response_model=UserResponse)
async def get_profile(current_user: User = Depends(get_current_user)):
    """Get own profile - users can only see their own data."""
    return current_user


@router.put("/profile", response_model=UserResponse)
async def update_profile(
    data: UserUpdate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Update own profile fields only."""
    if data.full_name is not None:
        current_user.full_name = data.full_name
    if data.username is not None:
        existing = await db.execute(
            select(User).where(User.username == data.username, User.id != current_user.id)
        )
        if existing.scalar_one_or_none():
            raise HTTPException(status_code=409, detail="Username taken")
        current_user.username = data.username
    return current_user


@router.get("/admin/users", response_model=AdminUserList)
async def admin_list_users(
    skip: int = 0,
    limit: int = 50,
    admin: User = Depends(require_admin),
    db: AsyncSession = Depends(get_db),
):
    """Admin-only: list all users with pagination."""
    count_result = await db.execute(select(func.count()).select_from(User))
    total = count_result.scalar() or 0

    result = await db.execute(select(User).offset(skip).limit(min(limit, 100)))
    users = result.scalars().all()
    return AdminUserList(users=users, total=total)


@router.put("/admin/users/{user_id}/role", response_model=UserResponse)
async def admin_update_role(
    user_id: UUID,
    data: RoleUpdate,
    request: Request,
    admin: User = Depends(require_admin),
    db: AsyncSession = Depends(get_db),
):
    """Admin-only: change user role with audit logging."""
    result = await db.execute(select(User).where(User.id == user_id))
    user = result.scalar_one_or_none()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    if user.id == admin.id and data.role != "admin":
        raise HTTPException(status_code=400, detail="Cannot demote yourself")

    old_role = user.role
    user.role = data.role

    await log_event(
        db,
        event_type="role_changed",
        event_category="admin",
        severity="warning",
        user_id=admin.id,
        ip_address=get_client_ip(request),
        resource_type="user",
        resource_id=str(user_id),
        details={"old_role": old_role, "new_role": data.role},
    )
    return user


@router.delete("/admin/users/{user_id}", response_model=MessageResponse)
async def admin_deactivate_user(
    user_id: UUID,
    request: Request,
    admin: User = Depends(require_admin),
    db: AsyncSession = Depends(get_db),
):
    """Admin-only: deactivate user account."""
    result = await db.execute(select(User).where(User.id == user_id))
    user = result.scalar_one_or_none()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    user.is_active = False

    await log_event(
        db,
        event_type="user_deactivated",
        event_category="admin",
        severity="warning",
        user_id=admin.id,
        ip_address=get_client_ip(request),
        resource_id=str(user_id),
    )
    return MessageResponse(message="User deactivated")
