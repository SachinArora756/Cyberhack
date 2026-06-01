"""
CyberVerse Main Application
============================
Entry point for the FastAPI backend.

Route structure:
  /api/v1/secure/*   - Production-safe implementations
  /api/v1/training/* - Intentionally vulnerable (local only)
  /api/v1/graphql/*  - GraphQL endpoints
  /api/v1/labs/*     - Security lab documentation
"""

from contextlib import asynccontextmanager
from pathlib import Path

import structlog
from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from slowapi import Limiter, _rate_limit_exceeded_handler
from slowapi.errors import RateLimitExceeded
from slowapi.util import get_remote_address
from strawberry.fastapi import GraphQLRouter

from app.agents.orchestrator import router as agents_router
from app.api.graphql.schema import secure_schema, training_schema
from app.api.labs.agentic_security import router as agentic_lab_router
from app.api.labs.ai_security import router as ai_lab_router
from app.api.secure.admin import router as secure_admin_router
from app.api.secure.auth import router as secure_auth_router
from app.api.secure.files import router as secure_files_router
from app.api.secure.monitoring import router as monitoring_router
from app.api.secure.notes import router as secure_notes_router
from app.api.secure.rag import router as secure_rag_router
from app.api.secure.users import router as secure_users_router
from app.api.training.auth import router as training_auth_router
from app.api.training.files import router as training_files_router
from app.api.training.notes import router as training_notes_router
from app.api.training.rag import router as training_rag_router
from app.api.training.users import router as training_users_router
from app.config import get_settings
from app.database import AsyncSessionLocal
from app.security.middleware import TrainingModeGuard

settings = get_settings()
limiter = Limiter(key_func=get_remote_address, default_limits=[f"{settings.rate_limit_per_minute}/minute"])
logger = structlog.get_logger()


async def graphql_context(request: Request):
    """Provide request and DB session to GraphQL resolvers."""
    async with AsyncSessionLocal() as db:
        return {"request": request, "db": db}


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Startup: create upload directories and log mode."""
    Path(settings.upload_dir).mkdir(parents=True, exist_ok=True)
    Path(settings.training_upload_dir).mkdir(parents=True, exist_ok=True)
    logger.info(
        "CyberVerse starting",
        environment=settings.environment,
        training_allowed=settings.is_training_allowed,
    )
    yield


app = FastAPI(
    title="CyberVerse",
    description="LOCAL-ONLY Cybersecurity Learning Platform",
    version=settings.app_version,
    lifespan=lifespan,
    docs_url="/docs" if settings.environment != "production" else None,
    redoc_url="/redoc" if settings.environment != "production" else None,
)

app.state.limiter = limiter
app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins_list,
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "DELETE", "PATCH"],
    allow_headers=["*"],
)
app.add_middleware(TrainingModeGuard)

# Secure routes
secure_prefix = "/api/v1/secure"
app.include_router(secure_auth_router, prefix=secure_prefix)
app.include_router(secure_users_router, prefix=secure_prefix)
app.include_router(secure_notes_router, prefix=secure_prefix)
app.include_router(secure_files_router, prefix=secure_prefix)
app.include_router(secure_admin_router, prefix=secure_prefix)
app.include_router(monitoring_router, prefix=secure_prefix)
app.include_router(secure_rag_router, prefix=secure_prefix)

# Training routes (guarded by middleware)
training_prefix = "/api/v1/training"
app.include_router(training_auth_router, prefix=training_prefix)
app.include_router(training_users_router, prefix=training_prefix)
app.include_router(training_notes_router, prefix=training_prefix)
app.include_router(training_files_router, prefix=training_prefix)
app.include_router(training_rag_router, prefix=training_prefix)

# Labs & agents
app.include_router(ai_lab_router, prefix="/api/v1")
app.include_router(agentic_lab_router, prefix="/api/v1")
app.include_router(agents_router, prefix="/api/v1/secure")

# GraphQL
app.include_router(
    GraphQLRouter(secure_schema, context_getter=graphql_context),
    prefix="/api/v1/graphql/secure",
)
app.include_router(
    GraphQLRouter(training_schema, context_getter=graphql_context),
    prefix="/api/v1/graphql/training",
)


@app.get("/")
async def root():
    return {
        "name": "CyberVerse",
        "version": settings.app_version,
        "mode": settings.cyberverse_mode.value,
        "training_allowed": settings.is_training_allowed,
        "docs": "/docs",
        "warning": "Training endpoints contain intentional vulnerabilities for local education only",
    }


@app.get("/health")
async def health():
    return {"status": "healthy", "environment": settings.environment}
