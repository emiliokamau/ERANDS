"""Thin HTTP router for Feature 02 (User Profiles & Vibe Cards)."""

from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Response, status
from sqlalchemy.orm import Session

from app.core.auth import AuthPrincipal, get_current_principal
from app.integrations.erands import TripHistoryQuery
from app.integrations.media import MediaAssetValidator
from app.integrations.verification import VerificationBadgeQuery
from app.modules.profiles.queries import get_public_vibe_card
from app.modules.profiles.schemas import (
    InitializeProfileRequest,
    ProfileResponse,
    PublicVibeCardResponse,
    ReplaceInterestsRequest,
    TravelInterestResponse,
    UpdateProfileRequest,
)
from app.modules.profiles.service import ProfileService
from app.shared.cache import CacheBackend, get_cache
from app.shared.database import get_db

router = APIRouter()


def get_media_validator() -> MediaAssetValidator | None:
    """Dependency hook for Feature 13 / shared media asset validation."""
    return None


def get_badge_query() -> VerificationBadgeQuery:
    """Dependency hook for Feature 03 verification badge lookup."""
    raise HTTPException(
        status_code=status.HTTP_501_NOT_IMPLEMENTED,
        detail="Verification badge provider is not yet integrated (Feature 03 pending).",
    )


def get_trip_query() -> TripHistoryQuery:
    """Dependency hook for Features 04/05 trip history lookup."""
    raise HTTPException(
        status_code=status.HTTP_501_NOT_IMPLEMENTED,
        detail="Trip history provider is not yet integrated (Features 04/05 pending).",
    )


def get_profile_service(
    cache: CacheBackend = Depends(get_cache),
    media_validator: MediaAssetValidator | None = Depends(get_media_validator),
) -> ProfileService:
    return ProfileService(cache=cache, media_validator=media_validator)


@router.post(
    "/me/initialize",
    response_model=ProfileResponse,
    status_code=status.HTTP_201_CREATED,
)
def initialize_my_profile(
    payload: InitializeProfileRequest,
    response: Response,
    principal: AuthPrincipal = Depends(get_current_principal),
    db: Session = Depends(get_db),
    service: ProfileService = Depends(get_profile_service),
) -> ProfileResponse:
    """Idempotently initialize the authenticated user's profile."""
    profile, created = service.initialize_profile(db, principal, payload)
    response.status_code = status.HTTP_201_CREATED if created else status.HTTP_200_OK
    return profile


@router.get("/me", response_model=ProfileResponse)
def get_my_profile(
    principal: AuthPrincipal = Depends(get_current_principal),
    db: Session = Depends(get_db),
    service: ProfileService = Depends(get_profile_service),
) -> ProfileResponse:
    """Fetch the authenticated user's own profile."""
    return service.get_my_profile(db, principal)


@router.patch("/me", response_model=ProfileResponse)
def update_my_profile(
    payload: UpdateProfileRequest,
    principal: AuthPrincipal = Depends(get_current_principal),
    db: Session = Depends(get_db),
    service: ProfileService = Depends(get_profile_service),
) -> ProfileResponse:
    """Update the authenticated user's profile with optimistic concurrency."""
    return service.update_my_profile(db, principal, payload)


@router.put("/me/interests", response_model=ProfileResponse)
def replace_my_interests(
    payload: ReplaceInterestsRequest,
    principal: AuthPrincipal = Depends(get_current_principal),
    db: Session = Depends(get_db),
    service: ProfileService = Depends(get_profile_service),
) -> ProfileResponse:
    """Atomically replace the authenticated user's selected travel interests."""
    return service.replace_my_interests(db, principal, payload)


@router.get("/interests", response_model=list[TravelInterestResponse])
def list_active_interests(
    principal: AuthPrincipal = Depends(get_current_principal),
    db: Session = Depends(get_db),
    service: ProfileService = Depends(get_profile_service),
) -> list[TravelInterestResponse]:
    """List active travel interests from the curated catalogue."""
    return service.list_interests(db, principal)


@router.get("/{user_id}/vibe-card", response_model=PublicVibeCardResponse)
def read_vibe_card(
    user_id: UUID,
    principal: AuthPrincipal = Depends(get_current_principal),
    db: Session = Depends(get_db),
    cache: CacheBackend = Depends(get_cache),
    badge_query: VerificationBadgeQuery = Depends(get_badge_query),
    trip_query: TripHistoryQuery = Depends(get_trip_query),
    media_validator: MediaAssetValidator | None = Depends(get_media_validator),
) -> PublicVibeCardResponse:
    """Read a public-safe Vibe Card (enforces auth & visibility before cache)."""
    return get_public_vibe_card(
        db,
        user_id,
        principal,
        cache=cache,
        badge_query=badge_query,
        trip_query=trip_query,
        media_validator=media_validator,
    )


@router.delete("/me/avatar", response_model=ProfileResponse)
def detach_my_avatar(
    principal: AuthPrincipal = Depends(get_current_principal),
    db: Session = Depends(get_db),
    service: ProfileService = Depends(get_profile_service),
) -> ProfileResponse:
    """Detach the authenticated user's avatar media reference."""
    return service.detach_my_avatar(db, principal)
