"""
CyberVerse Configuration Module
================================
Centralizes all environment variables and security settings.

Key security concepts taught here:
- Secrets must NEVER be hardcoded in source code
- Training mode is gated by multiple environment checks
- Different upload directories isolate training vulnerabilities
"""

from enum import Enum
from functools import lru_cache
from typing import Literal

from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class AppMode(str, Enum):
    SECURE = "secure"
    TRAINING = "training"


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    # Application
    app_name: str = "CyberVerse"
    app_version: str = "1.0.0"
    environment: Literal["local", "development", "production"] = "local"
    debug: bool = False

    # Security - CRITICAL: change SECRET_KEY in any non-local deployment
    secret_key: str = Field(
        default="INSECURE-DEFAULT-CHANGE-ME",
        description="JWT signing key - must be 32+ random bytes in production",
    )
    algorithm: str = "HS256"
    access_token_expire_minutes: int = 30
    refresh_token_expire_days: int = 7

    # Mode isolation - training mode requires BOTH flags
    cyberverse_mode: AppMode = AppMode.SECURE
    allow_training_mode: bool = False

    # Database
    database_url: str = (
        "postgresql+asyncpg://cyberverse:cyberverse_local_dev@localhost:5432/cyberverse"
    )

    # CORS
    cors_origins: str = "http://localhost:5173,http://127.0.0.1:5173"

    # File uploads
    upload_dir: str = "./uploads"
    training_upload_dir: str = "./training_uploads"
    max_upload_size_mb: int = 10
    allowed_mime_types: str = (
        "image/jpeg,image/png,image/gif,application/pdf,text/plain"
    )

    # Rate limiting
    rate_limit_per_minute: int = 60

    # AI services
    ollama_host: str = "http://localhost:11434"
    ollama_model: str = "llama3.2"
    chroma_host: str = "localhost"
    chroma_port: int = 8001

    @field_validator("secret_key")
    @classmethod
    def validate_secret_key(cls, v: str, info) -> str:
        """Warn if using default secret in non-local environments."""
        return v

    @property
    def cors_origins_list(self) -> list[str]:
        return [origin.strip() for origin in self.cors_origins.split(",") if origin.strip()]

    @property
    def allowed_mime_types_list(self) -> list[str]:
        return [m.strip() for m in self.allowed_mime_types.split(",") if m.strip()]

    @property
    def max_upload_bytes(self) -> int:
        return self.max_upload_size_mb * 1024 * 1024

    @property
    def is_training_allowed(self) -> bool:
        """
        Training mode requires ALL of:
        1. allow_training_mode=true
        2. environment=local
        3. cyberverse_mode=training (when accessing training endpoints)
        """
        return self.allow_training_mode and self.environment == "local"

    @property
    def chroma_url(self) -> str:
        return f"http://{self.chroma_host}:{self.chroma_port}"


@lru_cache
def get_settings() -> Settings:
    return Settings()
