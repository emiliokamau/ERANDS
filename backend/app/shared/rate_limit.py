"""Global Redis-backed API rate-limiter middleware hook.

Provides a thin, central rate-limiting policy hook so feature modules never
create separate per-module rate limiters.
"""

import logging
import time

from starlette.middleware.base import BaseHTTPMiddleware, RequestResponseEndpoint
from starlette.requests import Request
from starlette.responses import Response

from app.core.config import get_settings
from app.core.errors import error_response
from app.shared.cache import get_redis_client

logger = logging.getLogger(__name__)


class RateLimitMiddleware(BaseHTTPMiddleware):
    """Central fixed-window Redis rate limiter middleware."""

    async def dispatch(
        self, request: Request, call_next: RequestResponseEndpoint
    ) -> Response:
        settings_provider = request.app.dependency_overrides.get(
            get_settings, get_settings
        )
        settings = settings_provider()
        if not settings.API_RATE_LIMIT_ENABLED or request.url.path == "/health":
            return await call_next(request)

        client_ip = request.client.host if request.client else "unknown"
        window = int(time.time() // 60)
        key = f"ratelimit:v1:ip:{client_ip}:{window}"

        try:
            redis_client = get_redis_client()
            current = redis_client.incr(key)
            if current == 1:
                redis_client.expire(key, 60)
            if current > settings.API_RATE_LIMIT_REQUESTS_PER_MINUTE:
                return error_response(
                    status_code=429,
                    code="RATE_LIMIT_EXCEEDED",
                    message="Rate limit exceeded. Please try again shortly.",
                )
        except Exception as exc:
            # Fail open if Redis is unavailable so core API traffic is not blocked.
            logger.warning("Rate limiter Redis check skipped: %s", type(exc).__name__)

        return await call_next(request)
