"""Secure authentication endpoints - production-safe implementation."""

from datetime import UTC, datetime, timedelta

from fastapi import APIRouter, Depends, HTTPException, Request, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import get_settings
from app.database import get_db
from app.models import PasswordResetToken, Session, User
from app.schemas import (
    MFAEnableRequest,
    MFASetupResponse,
    MessageResponse,
    PasswordResetConfirm,
    PasswordResetRequest,
    TokenResponse,
    UserLogin,
    UserResponse,
    UserSignup,
)
from app.security.crypto import (
    create_access_token,
    create_refresh_token,
    decode_token,
    generate_mfa_secret,
    generate_reset_token,
    generate_session_token,
    get_mfa_provisioning_uri,
    hash_password,
    verify_mfa_code,
    verify_password,
)
from app.security.deps import get_client_ip, get_current_user
from app.services.audit import log_event

router = APIRouter(prefix="/auth", tags=["Secure Auth"])
settings = get_settings()


@router.post("/signup", response_model=UserResponse, status_code=201)
async def signup(
    data: UserSignup,
    request: Request,
    db: AsyncSession = Depends(get_db),
):
    """
    Register a new user with password strength validation.
    Passwords are bcrypt-hashed before storage.
    """
    existing = await db.execute(
        select(User).where((User.email == data.email) | (User.username == data.username))
    )
    if existing.scalar_one_or_none():
        raise HTTPException(status_code=409, detail="Email or username already registered")

    user = User(
        email=data.email,
        username=data.username,
        hashed_password=hash_password(data.password),
        full_name=data.full_name,
        role="user",
    )
    db.add(user)
    await db.flush()

    await log_event(
        db,
        event_type="user_signup",
        event_category="auth",
        user_id=user.id,
        ip_address=get_client_ip(request),
        user_agent=request.headers.get("User-Agent"),
    )

    return user


@router.post("/login", response_model=TokenResponse)
async def login(
    data: UserLogin,
    request: Request,
    db: AsyncSession = Depends(get_db),
):
    """
    Secure login flow:
    1. Verify credentials (constant-time bcrypt compare)
    2. Check MFA if enabled
    3. Issue short-lived access token + refresh token
    4. Store server-side session for revocation capability
    """
    result = await db.execute(select(User).where(User.email == data.email))
    user = result.scalar_one_or_none()

    if user is None or not verify_password(data.password, user.hashed_password):
        await log_event(
            db,
            event_type="login_failed",
            event_category="auth",
            severity="warning",
            ip_address=get_client_ip(request),
            details={"email": data.email, "reason": "invalid_credentials"},
        )
        raise HTTPException(status_code=401, detail="Invalid email or password")

    if not user.is_active:
        raise HTTPException(status_code=403, detail="Account deactivated")

    if user.mfa_enabled:
        if not data.mfa_code:
            raise HTTPException(status_code=401, detail="MFA code required")
        if not user.mfa_secret or not verify_mfa_code(user.mfa_secret, data.mfa_code):
            await log_event(
                db,
                event_type="mfa_failed",
                event_category="auth",
                severity="warning",
                user_id=user.id,
                ip_address=get_client_ip(request),
            )
            raise HTTPException(status_code=401, detail="Invalid MFA code")

    access_token = create_access_token(
        user.id,
        extra_claims={"role": user.role, "email": user.email},
    )
    refresh_token = create_refresh_token(user.id)

    session = Session(
        user_id=user.id,
        session_token=generate_session_token(),
        refresh_token=refresh_token,
        ip_address=get_client_ip(request),
        user_agent=request.headers.get("User-Agent"),
        expires_at=datetime.now(UTC) + timedelta(days=settings.refresh_token_expire_days),
    )
    db.add(session)

    await log_event(
        db,
        event_type="login_success",
        event_category="auth",
        user_id=user.id,
        ip_address=get_client_ip(request),
    )

    return TokenResponse(
        access_token=access_token,
        refresh_token=refresh_token,
        expires_in=settings.access_token_expire_minutes * 60,
    )


@router.post("/logout", response_model=MessageResponse)
async def logout(
    request: Request,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Revoke all active sessions for the user."""
    result = await db.execute(
        select(Session).where(
            Session.user_id == current_user.id,
            Session.revoked_at.is_(None),
        )
    )
    sessions = result.scalars().all()
    now = datetime.now(UTC)
    for s in sessions:
        s.revoked_at = now

    await log_event(
        db,
        event_type="logout",
        event_category="auth",
        user_id=current_user.id,
        ip_address=get_client_ip(request),
    )

    return MessageResponse(message="Logged out successfully")


@router.post("/refresh", response_model=TokenResponse)
async def refresh_token(
    refresh_token: str,
    db: AsyncSession = Depends(get_db),
):
    """Exchange refresh token for new access token."""
    try:
        payload = decode_token(refresh_token)
        if payload.get("type") != "refresh":
            raise HTTPException(status_code=401, detail="Invalid token type")
    except Exception:
        raise HTTPException(status_code=401, detail="Invalid refresh token")

    result = await db.execute(
        select(Session).where(
            Session.refresh_token == refresh_token,
            Session.revoked_at.is_(None),
        )
    )
    session = result.scalar_one_or_none()
    if session is None or session.expires_at < datetime.now(UTC):
        raise HTTPException(status_code=401, detail="Session expired or revoked")

    user_result = await db.execute(select(User).where(User.id == session.user_id))
    user = user_result.scalar_one()

    new_access = create_access_token(user.id, extra_claims={"role": user.role})
    return TokenResponse(
        access_token=new_access,
        refresh_token=refresh_token,
        expires_in=settings.access_token_expire_minutes * 60,
    )


@router.post("/password-reset/request", response_model=MessageResponse)
async def request_password_reset(
    data: PasswordResetRequest,
    request: Request,
    db: AsyncSession = Depends(get_db),
):
    """
    Request password reset. Always returns success to prevent email enumeration.
    In production, send token via email. Here we log it for local learning.
    """
    result = await db.execute(select(User).where(User.email == data.email))
    user = result.scalar_one_or_none()

    if user:
        token = generate_reset_token()
        reset = PasswordResetToken(
            user_id=user.id,
            token=token,
            expires_at=datetime.now(UTC) + timedelta(hours=1),
        )
        db.add(reset)
        await log_event(
            db,
            event_type="password_reset_requested",
            event_category="auth",
            user_id=user.id,
            ip_address=get_client_ip(request),
            details={"token_for_local_dev": token},
        )

    return MessageResponse(
        message="If the email exists, a reset link has been sent",
        detail="Check audit logs in local dev for reset token",
    )


@router.post("/password-reset/confirm", response_model=MessageResponse)
async def confirm_password_reset(
    data: PasswordResetConfirm,
    db: AsyncSession = Depends(get_db),
):
    """Confirm password reset with one-time token."""
    result = await db.execute(
        select(PasswordResetToken).where(
            PasswordResetToken.token == data.token,
            PasswordResetToken.used_at.is_(None),
        )
    )
    reset = result.scalar_one_or_none()

    if reset is None or reset.expires_at < datetime.now(UTC):
        raise HTTPException(status_code=400, detail="Invalid or expired reset token")

    user_result = await db.execute(select(User).where(User.id == reset.user_id))
    user = user_result.scalar_one()
    user.hashed_password = hash_password(data.new_password)
    reset.used_at = datetime.now(UTC)

    await log_event(db, event_type="password_reset_completed", event_category="auth", user_id=user.id)
    return MessageResponse(message="Password reset successfully")


@router.post("/mfa/setup", response_model=MFASetupResponse)
async def setup_mfa(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Generate MFA secret and QR provisioning URI."""
    secret = generate_mfa_secret()
    current_user.mfa_secret = secret
    qr_uri = get_mfa_provisioning_uri(secret, current_user.email)
    backup_codes = [generate_reset_token()[:8] for _ in range(5)]
    return MFASetupResponse(secret=secret, qr_uri=qr_uri, backup_codes=backup_codes)


@router.post("/mfa/enable", response_model=MessageResponse)
async def enable_mfa(
    data: MFAEnableRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Enable MFA after verifying TOTP code."""
    if not current_user.mfa_secret:
        raise HTTPException(status_code=400, detail="Run MFA setup first")
    if not verify_mfa_code(current_user.mfa_secret, data.code):
        raise HTTPException(status_code=400, detail="Invalid MFA code")
    current_user.mfa_enabled = True
    return MessageResponse(message="MFA enabled successfully")


@router.get("/me", response_model=UserResponse)
async def get_me(current_user: User = Depends(get_current_user)):
    """Return current authenticated user profile."""
    return current_user
