"""Read-only verification badge interface and Celery cache-invalidation consumer.

Feature 03 (Verification) owns the concrete `VerificationBadgeQuery` implementation.
"""

from datetime import datetime
from typing import Literal, Protocol
from uuid import UUID

from pydantic import BaseModel

from app.shared.cache import CacheBackend, RedisCache
from app.shared.celery_app import celery_app

VerificationTier = Literal["TIER_0", "TIER_1", "TIER_2"]

# DRIFT-004: Accepted verification event names until unified with Feature 03/04.
VERIFICATION_INVALIDATION_EVENTS = frozenset(
    {
        "verification.case.approved",
        "verification.case.expired",
        "verification.status_changed",
        "VerificationBadgeChanged",
    }
)


class VerificationBadge(BaseModel):
    """Narrow read-only verification badge projection for Vibe Cards."""

    tier: VerificationTier
    label: str


class VerificationBadgeQuery(Protocol):
    """Interface for querying a user's authoritative verification badge."""

    def get_badge(
        self, user_id: UUID, *, phone_verified_at: datetime | None = None
    ) -> VerificationBadge: ...


def handle_verification_event(
    *,
    event_id: str,
    event_name: str,
    user_id: UUID,
    cache: CacheBackend | None = None,
) -> bool:
    """Idempotently evict a user's cached Vibe Card on verification events."""
    if event_name not in VERIFICATION_INVALIDATION_EVENTS:
        return False

    cache_backend = cache or RedisCache()
    dedup_key = f"profile:v1:event-dedup:verification:{event_id}"
    if cache_backend.get(dedup_key) is not None:
        return False

    vibe_card_key = f"profile:v1:vibe-card:{user_id}:members"
    cache_backend.delete(vibe_card_key)
    cache_backend.set(dedup_key, "1", ttl_seconds=3600)
    return True


@celery_app.task(name="profiles.invalidate_vibe_card_on_verification_event")
def invalidate_vibe_card_on_verification_event(
    event_id: str, event_name: str, user_id: str
) -> bool:
    """Celery task for asynchronous Vibe Card cache eviction on F03 events."""
    return handle_verification_event(
        event_id=event_id,
        event_name=event_name,
        user_id=UUID(user_id),
    )
