"""
Training mode guard middleware.

CRITICAL SECURITY BOUNDARY:
Training endpoints are ONLY accessible when:
1. ALLOW_TRAINING_MODE=true
2. ENVIRONMENT=local
3. Request path starts with /api/v1/training/

This middleware blocks training routes in any other configuration.
"""

from fastapi import Request, Response
from starlette.middleware.base import BaseHTTPMiddleware, RequestResponseEndpoint
from starlette.responses import JSONResponse

from app.config import get_settings


class TrainingModeGuard(BaseHTTPMiddleware):
    TRAINING_PREFIX = "/api/v1/training"

    async def dispatch(
        self, request: Request, call_next: RequestResponseEndpoint
    ) -> Response:
        settings = get_settings()

        if request.url.path.startswith(self.TRAINING_PREFIX):
            if not settings.is_training_allowed:
                return JSONResponse(
                    status_code=403,
                    content={
                        "error": "Training mode disabled",
                        "detail": (
                            "Training endpoints require ALLOW_TRAINING_MODE=true "
                            "and ENVIRONMENT=local. Never enable in production."
                        ),
                    },
                )

        return await call_next(request)
