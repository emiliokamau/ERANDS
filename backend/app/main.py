"""FastAPI modular monolith entrypoint for Erands."""

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.v1.router import v1_router
from app.core.config import Settings, get_settings
from app.core.errors import register_exception_handlers
from app.shared.rate_limit import RateLimitMiddleware

_STANDARD_CORS_HEADERS = ["Authorization", "Content-Type", "Idempotency-Key"]


def create_app(settings_override: Settings | None = None) -> FastAPI:
    """Create and configure the FastAPI application."""
    settings = settings_override or get_settings()
    app = FastAPI(
        title=settings.APP_NAME,
        version="0.1.0",
        description="Erands modular monolith API (Feature 02 Profiles & Vibe Cards).",
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.CORS_ALLOWED_ORIGINS,
        allow_credentials=True,
        allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"],
        allow_headers=list(_STANDARD_CORS_HEADERS),
    )
    app.add_middleware(RateLimitMiddleware)
    register_exception_handlers(app)

    @app.get("/health", tags=["health"])
    def health_check() -> dict[str, str]:
        return {"status": "ok"}

    app.include_router(v1_router, prefix="/api/v1")
    return app


app = create_app()
