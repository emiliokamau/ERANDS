"""Shared Celery application definition for background tasks."""

from celery import Celery  # type: ignore[import-not-found]

from app.core.config import get_settings


def create_celery_app() -> Celery:
    """Build the shared Celery app configured from CELERY_BROKER_URL."""
    settings = get_settings()
    app = Celery("erands", broker=settings.CELERY_BROKER_URL)
    app.conf.update(
        task_serializer="json",
        accept_content=["json"],
        result_serializer="json",
        timezone="UTC",
        enable_utc=True,
    )
    return app


celery_app = create_celery_app()
