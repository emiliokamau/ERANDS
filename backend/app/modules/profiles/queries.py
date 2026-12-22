"""Narrow cross-module read model for Feature 02 Vibe Cards."""

from datetime import datetime
import logging
from uuid import UUID

from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from app.core.auth import AuthPrincipal
from app.core.config import get_settings
from app.integrations.erands import TripHistoryQuery
from app.integrations.media import DEFAULT_AVATAR_URL, MediaAssetValidator
from app.integrations.verification import VerificationBadgeQuery
from app.modules.profiles.models import UserProfile
from app.modules.profiles.permissions import (
    assert_can_view_vibe_card,
    require_active_account,
)
from app.modules.profiles.repository import ProfileRepository
from app.modules.profiles.schemas import (
    PublicLocation,
    PublicVibeCardResponse,
    TravelInterestResponse,
)
from app.shared.cache import CacheBackend, RedisCache

logger = logging.getLogger(__name__)


def vibe_card_cache_key(user_id: UUID) -> str:
    """Canonical Redis key for members-visible Vibe Cards (DRIFT-005)."""
    return f"profile:v1:vibe-card:{user_id}:members"


def compose_vibe_card(
    profile: UserProfile,
    *,
    viewer_user_id: UUID,
    phone_verified_at: datetime | None,
    badge_query: VerificationBadgeQuery,
    trip_query: TripHistoryQuery,
    media_validator: MediaAssetValidator | None = None,
) -> PublicVibeCardResponse:
    """Build a strictly public-safe Vibe Card from a UserProfile and read seams."""
    badge = badge_query.get_badge(
        profile.user_id, phone_verified_at=phone_verified_at
    )
    trips = trip_query.get_trip_history(
        profile.user_id, viewer_user_id=viewer_user_id
    )
    avatar_url = (
        media_validator.resolve_avatar_url(profile.avatar_media_id)
        if media_validator is not None
        else DEFAULT_AVATAR_URL
    )

    location: PublicLocation | None = None
    if profile.show_location and (profile.county_code or profile.locality):
        location = PublicLocation(
            county_code=profile.county_code,
            locality=profile.locality,
        )

    interests = [
        TravelInterestResponse(
            id=pi.interest.id,
            slug=pi.interest.slug,
            label=pi.interest.label,
        )
        for pi in profile.profile_interests
        if pi.interest and pi.interest.active
    ]

    return PublicVibeCardResponse(
        user_id=profile.user_id,
        display_name=profile.display_name,
        bio=profile.bio,
        avatar_url=avatar_url,
        verification_badge=badge,
        interests=interests,
        location=location,
        # OPEN-002: date_of_birth is excluded from F02 v1; never expose age/DOB.
        age_display=None,
        completed_trips_count=trips.completed_trips_count,
        allowed_trips=trips.allowed_trips,
        profile_visibility=profile.profile_visibility,  # type: ignore[arg-type]
    )


def get_public_vibe_card(
    db: Session,
    user_id: UUID,
    viewer_principal: AuthPrincipal,
    *,
    badge_query: VerificationBadgeQuery,
    trip_query: TripHistoryQuery,
    media_validator: MediaAssetValidator | None = None,
    repo: ProfileRepository | None = None,
    cache: CacheBackend | None = None,
) -> PublicVibeCardResponse:
    """Exported read model for public-safe Vibe Cards.

    Enforces authentication and visibility BEFORE reading Redis cache.
    Falls back to PostgreSQL if Redis fails.
    """
    require_active_account(viewer_principal)

    repository = repo or ProfileRepository()
    visibility_row = repository.get_visibility_by_user_id(db, user_id)
    if visibility_row is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Profile not found.",
        )

    profile_user_id, profile_visibility = visibility_row
    assert_can_view_vibe_card(profile_user_id, profile_visibility, viewer_principal)

    cache_backend = cache or RedisCache()
    cache_key = vibe_card_cache_key(user_id)

    if profile_visibility == "MEMBERS_ONLY":
        cached_raw = cache_backend.get(cache_key)
        if cached_raw is not None:
            try:
                return PublicVibeCardResponse.model_validate_json(cached_raw)
            except Exception:
                logger.warning("Ignoring corrupt Vibe Card cache payload for %s", user_id)

    profile = repository.get_by_user_id(db, user_id)
    if profile is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Profile not found.",
        )

    owner_phone_verified_at = (
        viewer_principal.phone_verified_at
        if viewer_principal.user_id == profile.user_id
        else None
    )

    vibe_card = compose_vibe_card(
        profile,
        viewer_user_id=viewer_principal.user_id,
        phone_verified_at=owner_phone_verified_at,
        badge_query=badge_query,
        trip_query=trip_query,
        media_validator=media_validator,
    )

    if profile_visibility == "MEMBERS_ONLY":
        ttl = get_settings().VIBE_CARD_CACHE_TTL_SECONDS
        cache_backend.set(cache_key, vibe_card.model_dump_json(), ttl_seconds=ttl)

    return vibe_card
