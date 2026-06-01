"""
TRAINING MODE ONLY - Intentionally vulnerable authentication.

VULNERABILITIES DEMONSTRATED:
1. Weak password storage (MD5 - NEVER use in production)
2. JWT with 'none' algorithm acceptance
3. No rate limiting on login
4. User enumeration via different error messages
5. Session fixation (reuses provided session ID)
6. Credentials in JWT payload (information disclosure)
7. No MFA enforcement bypass

NEVER deploy this module outside local training environment.
"""

import hashlib
import json
import base64
from datetime import UTC, datetime, timedelta

from fastapi import APIRouter, Depends, HTTPException, Request
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.models import User
from app.schemas import MessageResponse, TokenResponse, UserLogin, UserSignup
from app.security.deps import get_client_ip
from app.services.audit import log_event

router = APIRouter(prefix="/auth", tags=["Training Auth - VULNERABLE"])


def _weak_hash(password: str) -> str:
    """VULNERABLE: MD5 without salt."""
    return hashlib.md5(password.encode()).hexdigest()


def _create_insecure_jwt(user_id: str, email: str, password: str, role: str) -> str:
    """
    VULNERABLE JWT creation:
    - Includes password in payload (information disclosure)
    - Uses weak signing
    - Acceptable with 'none' algorithm in decoder below
    """
    header = base64.urlsafe_b64encode(
        json.dumps({"alg": "HS256", "typ": "JWT"}).encode()
    ).decode().rstrip("=")

    payload = base64.urlsafe_b64encode(
        json.dumps({
            "sub": user_id,
            "email": email,
            "password": password,  # VULNERABLE: credential in token
            "role": role,
            "admin": role == "admin",  # VULNERABLE: client-trustable claim
            "exp": (datetime.now(UTC) + timedelta(days=365)).timestamp(),
        }).encode()
    ).decode().rstrip("=")

    # VULNERABLE: predictable signature
    signature = base64.urlsafe_b64encode(b"insecure_signature").decode().rstrip("=")
    return f"{header}.{payload}.{signature}"


@router.post("/signup", status_code=201)
async def vulnerable_signup(data: UserSignup, db: AsyncSession = Depends(get_db)):
    """VULNERABLE: No password strength check, MD5 hashing."""
    user = User(
        email=data.email,
        username=data.username,
        hashed_password=_weak_hash(data.password),
        full_name=data.full_name,
        role="user",
    )
    db.add(user)
    await db.flush()
    return {
        "id": str(user.id),
        "email": user.email,
        "warning": "TRAINING: Password stored with MD5 - easily crackable",
    }


@router.post("/login", response_model=TokenResponse)
async def vulnerable_login(
    data: UserLogin,
    request: Request,
    db: AsyncSession = Depends(get_db),
):
    """
    VULNERABLE login:
    - Reveals whether email exists (user enumeration)
    - No rate limiting
    - Long-lived tokens with sensitive data
    """
    result = await db.execute(select(User).where(User.email == data.email))
    user = result.scalar_one_or_none()

    if user is None:
        raise HTTPException(status_code=404, detail="Email not found in system")

    if user.hashed_password != _weak_hash(data.password):
        raise HTTPException(status_code=401, detail="Wrong password for this email")

    token = _create_insecure_jwt(
        str(user.id), user.email, data.password, user.role
    )

    await log_event(
        db,
        event_type="training_login",
        event_category="auth",
        user_id=user.id,
        ip_address=get_client_ip(request),
        mode="training",
        details={"vulnerability": "weak_jwt_with_credentials"},
    )

    return TokenResponse(
        access_token=token,
        refresh_token=token,
        expires_in=31536000,
    )


@router.post("/login/none-alg")
async def none_algorithm_demo(token: str):
    """
    Demonstrates JWT 'none' algorithm attack.
    Attacker modifies header alg to 'none' and removes signature.
    """
    parts = token.split(".")
    if len(parts) != 3:
        raise HTTPException(status_code=400, detail="Invalid JWT format")

    header = json.loads(base64.urlsafe_b64decode(parts[0] + "=="))
    payload = json.loads(base64.urlsafe_b64decode(parts[1] + "=="))

    # VULNERABLE: accepts 'none' algorithm
    if header.get("alg") in ("none", "None", "NONE", "HS256"):
        return {
            "accepted": True,
            "user_id": payload.get("sub"),
            "role": payload.get("role"),
            "admin": payload.get("admin"),
            "warning": "TRAINING: Never accept 'none' algorithm JWTs",
        }

    raise HTTPException(status_code=401, detail="Rejected")


@router.get("/users")
async def list_all_users(db: AsyncSession = Depends(get_db)):
    """VULNERABLE: Unauthenticated user listing."""
    result = await db.execute(select(User))
    users = result.scalars().all()
    return [
        {
            "id": str(u.id),
            "email": u.email,
            "username": u.username,
            "role": u.role,
            "hashed_password": u.hashed_password,
        }
        for u in users
    ]


@router.post("/escalate/{user_id}")
async def privilege_escalation(user_id: str, new_role: str = "admin", db: AsyncSession = Depends(get_db)):
    """VULNERABLE: No authorization on role change."""
    from uuid import UUID
    result = await db.execute(select(User).where(User.id == UUID(user_id)))
    user = result.scalar_one_or_none()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    user.role = new_role
    return MessageResponse(
        message=f"Role changed to {new_role}",
        detail="TRAINING: No auth required for privilege escalation",
    )
