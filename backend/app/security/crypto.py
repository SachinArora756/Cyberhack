"""
Security utilities: password hashing, JWT, MFA.

This module demonstrates SECURE cryptographic practices:
- bcrypt for password hashing (adaptive, salted)
- JWT with short expiry + refresh tokens
- TOTP for MFA simulation
"""

import secrets
from datetime import UTC, datetime, timedelta
from typing import Any
from uuid import UUID

import pyotp
from jose import JWTError, jwt
from passlib.context import CryptContext

from app.config import get_settings

settings = get_settings()

# bcrypt with automatic salt generation
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")


def hash_password(password: str) -> str:
    """Hash password using bcrypt. Never store plaintext passwords."""
    return pwd_context.hash(password)


def verify_password(plain_password: str, hashed_password: str) -> bool:
    """Constant-time password verification against bcrypt hash."""
    return pwd_context.verify(plain_password, hashed_password)


def create_access_token(
    subject: str | UUID,
    extra_claims: dict[str, Any] | None = None,
    expires_delta: timedelta | None = None,
) -> str:
    """
    Create a signed JWT access token.

    JWT structure: header.payload.signature
    - Header: algorithm (HS256) and type (JWT)
    - Payload: claims (sub, exp, iat, role, etc.)
    - Signature: HMAC-SHA256 of header+payload using SECRET_KEY
    """
    if expires_delta is None:
        expires_delta = timedelta(minutes=settings.access_token_expire_minutes)

    now = datetime.now(UTC)
    payload = {
        "sub": str(subject),
        "iat": now,
        "exp": now + expires_delta,
        "type": "access",
    }
    if extra_claims:
        payload.update(extra_claims)

    return jwt.encode(payload, settings.secret_key, algorithm=settings.algorithm)


def create_refresh_token(subject: str | UUID) -> str:
    """Longer-lived refresh token for obtaining new access tokens."""
    now = datetime.now(UTC)
    payload = {
        "sub": str(subject),
        "iat": now,
        "exp": now + timedelta(days=settings.refresh_token_expire_days),
        "type": "refresh",
        "jti": secrets.token_urlsafe(32),  # unique token ID for revocation
    }
    return jwt.encode(payload, settings.secret_key, algorithm=settings.algorithm)


def decode_token(token: str) -> dict[str, Any]:
    """
    Decode and validate JWT token.
    Raises JWTError if token is invalid, expired, or tampered.
    """
    return jwt.decode(token, settings.secret_key, algorithms=[settings.algorithm])


def generate_mfa_secret() -> str:
    """Generate a TOTP secret for MFA setup."""
    return pyotp.random_base32()


def get_mfa_provisioning_uri(secret: str, email: str) -> str:
    """Generate otpauth:// URI for QR code scanning."""
    totp = pyotp.TOTP(secret)
    return totp.provisioning_uri(name=email, issuer_name="CyberVerse")


def verify_mfa_code(secret: str, code: str) -> bool:
    """Verify a 6-digit TOTP code with 1-step window tolerance."""
    totp = pyotp.TOTP(secret)
    return totp.verify(code, valid_window=1)


def generate_reset_token() -> str:
    """Cryptographically secure password reset token."""
    return secrets.token_urlsafe(32)


def generate_session_token() -> str:
    """Cryptographically secure session identifier."""
    return secrets.token_urlsafe(48)
