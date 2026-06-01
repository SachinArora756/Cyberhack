"""
TRAINING MODE - IDOR and Broken Access Control vulnerabilities.
"""

from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.models import User
from app.schemas import RoleUpdate, UserResponse
from app.security.deps import get_optional_user

router = APIRouter(prefix="/users", tags=["Training Users - VULNERABLE"])


@router.get("/{user_id}", response_model=UserResponse)
async def get_any_user(
    user_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User | None = Depends(get_optional_user),
):
    """
    VULNERABLE IDOR: Any authenticated (or unauthenticated) user
    can access any user's profile by guessing UUIDs.
    """
    result = await db.execute(select(User).where(User.id == user_id))
    user = result.scalar_one_or_none()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    return user


@router.put("/{user_id}/role")
async def change_role_no_auth(
    user_id: UUID,
    data: RoleUpdate,
    db: AsyncSession = Depends(get_db),
):
    """VULNERABLE: Horizontal/vertical privilege escalation without auth."""
    result = await db.execute(select(User).where(User.id == user_id))
    user = result.scalar_one_or_none()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    user.role = data.role
    return {
        "message": f"Role updated to {data.role}",
        "vulnerability": "broken_access_control",
    }


@router.get("/admin/dashboard")
async def fake_admin_dashboard(db: AsyncSession = Depends(get_db)):
    """
    VULNERABLE: Admin dashboard accessible without role check.
    Only checks if URL contains 'admin' - security by obscurity.
    """
    result = await db.execute(select(User))
    users = result.scalars().all()
    return {
        "secret_admin_data": {
            "total_users": len(users),
            "users": [{"email": u.email, "role": u.role} for u in users],
        },
        "vulnerability": "missing_authorization",
    }
