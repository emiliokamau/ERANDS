"""Business rules, orchestration, and post-commit cache invalidation for Feature 02."""

from fastapi import HTTPException, status
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.auth import AuthPrincipal
from app.integrations.media import (
    DEFAULT_AVATAR_URL,
    MediaAssetValidator,
    MediaValidationError,
)
from app.modules.profiles.models import UserProfile
from app.modules.profiles.permissions import require_active_account
from app.modules.profiles.queries import vibe_card_cache_key
from app.modules.profiles.repository import (
    OptimisticConcurrencyError,
    ProfileRepository,
)
from app.modules.profiles.schemas import (
    InitializeProfileRequest,
    ProfileResponse,
    ReplaceInterestsRequest,
    TravelInterestResponse,
    UpdateProfileRequest,
)
from app.shared.cache import CacheBackend, RedisCache


def _to_profile_response(
    profile: UserProfile, media_validator: MediaAssetValidator | None
) -> ProfileResponse:
    interests = [
        TravelInterestResponse(
            id=pi.interest.id,
            slug=pi.interest.slug,
            label=pi.interest.label,
        )
        for pi in profile.profile_interests
        if pi.interest and pi.interest.active
    ]
    avatar_url = (
        media_validator.resolve_avatar_url(profile.avatar_media_id)
        if media_validator is not None
        else DEFAULT_AVATAR_URL
    )
    return ProfileResponse(
        id=profile.id,
        user_id=profile.user_id,
        display_name=profile.display_name,
        bio=profile.bio,
        avatar_media_id=profile.avatar_media_id,
        avatar_url=avatar_url,
        county_code=profile.county_code,
        locality=profile.locality,
        profile_visibility=profile.profile_visibility,  # type: ignore[arg-type]
        show_age=profile.show_age,
        show_location=profile.show_location,
        interests=interests,
        version=profile.version,
        created_at=profile.created_at,
        updated_at=profile.updated_at,
    )


class ProfileService:
    """Application service for Feature 02 profile mutations and owner reads."""

    def __init__(
        self,
        *,
        repo: ProfileRepository | None = None,
        cache: CacheBackend | None = None,
        media_validator: MediaAssetValidator | None = None,
    ) -> None:
        self.repo = repo or ProfileRepository()
        self.cache = cache or RedisCache()
        self.media_validator = media_validator

    def initialize_profile(
        self,
        db: Session,
        principal: AuthPrincipal,
        payload: InitializeProfileRequest,
    ) -> tuple[ProfileResponse, bool]:
        """Idempotently initialize the caller's profile.

        Returns `(ProfileResponse, created)` where `created` is True on first create.
        """
        require_active_account(principal)

        existing = self.repo.get_by_user_id(db, principal.user_id)
        if existing is not None:
            return _to_profile_response(existing, self.media_validator), False

        profile = self.repo.create_profile(
            db,
            user_id=principal.user_id,
            display_name=payload.display_name,
            bio=payload.bio,
            county_code=payload.county_code,
            locality=payload.locality,
            profile_visibility=payload.profile_visibility,
            show_age=payload.show_age,
            show_location=payload.show_location,
        )
        try:
            db.commit()
        except IntegrityError:
            db.rollback()
            concurrent = self.repo.get_by_user_id(db, principal.user_id)
            if concurrent is not None:
                return _to_profile_response(concurrent, self.media_validator), False
            raise

        db.refresh(profile)
        return _to_profile_response(profile, self.media_validator), True

    def get_my_profile(
        self, db: Session, principal: AuthPrincipal
    ) -> ProfileResponse:
        require_active_account(principal)
        profile = self.repo.get_by_user_id(db, principal.user_id)
        if profile is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Profile not initialized.",
            )
        return _to_profile_response(profile, self.media_validator)

    def update_my_profile(
        self,
        db: Session,
        principal: AuthPrincipal,
        payload: UpdateProfileRequest,
    ) -> ProfileResponse:
        require_active_account(principal)
        profile = self.repo.get_by_user_id(db, principal.user_id)
        if profile is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Profile not initialized.",
            )

        updates: dict[str, object] = {}
        for field in (
            "display_name",
            "bio",
            "county_code",
            "locality",
            "profile_visibility",
            "show_age",
            "show_location",
        ):
            if field in payload.model_fields_set:
                updates[field] = getattr(payload, field)

        if "avatar_media_id" in payload.model_fields_set:
            if payload.avatar_media_id is not None:
                if self.media_validator is None:
                    raise HTTPException(
                        status_code=status.HTTP_501_NOT_IMPLEMENTED,
                        detail="Media asset validator is not yet integrated.",
                    )
                try:
                    self.media_validator.validate_avatar_asset(
                        payload.avatar_media_id, principal.user_id
                    )
                except MediaValidationError as exc:
                    raise HTTPException(
                        status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
                        detail=str(exc),
                    ) from exc
            updates["avatar_media_id"] = payload.avatar_media_id

        try:
            updated = self.repo.update_profile_with_version(
                db,
                profile_id=profile.id,
                expected_version=payload.version,
                updates=updates,
            )
            db.commit()
        except OptimisticConcurrencyError as exc:
            db.rollback()
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=str(exc),
            ) from exc

        # Post-commit cache invalidation only after DB commit succeeds.
        self.cache.delete(vibe_card_cache_key(principal.user_id))
        return _to_profile_response(updated, self.media_validator)

    def replace_my_interests(
        self,
        db: Session,
        principal: AuthPrincipal,
        payload: ReplaceInterestsRequest,
    ) -> ProfileResponse:
        require_active_account(principal)
        profile = self.repo.get_by_user_id(db, principal.user_id)
        if profile is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Profile not initialized.",
            )

        active_interests = self.repo.get_active_interests_by_ids(
            db, payload.interest_ids
        )
        if len(active_interests) != len(payload.interest_ids):
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
                detail="One or more interest_ids are invalid or inactive.",
            )

        self.repo.replace_profile_interests(
            db, profile_id=profile.id, interest_ids=payload.interest_ids
        )
        db.commit()
        db.expire_all()

        refreshed = self.repo.get_by_user_id(db, principal.user_id)
        assert refreshed is not None
        self.cache.delete(vibe_card_cache_key(principal.user_id))
        return _to_profile_response(refreshed, self.media_validator)

    def list_interests(
        self, db: Session, principal: AuthPrincipal
    ) -> list[TravelInterestResponse]:
        require_active_account(principal)
        rows = self.repo.list_active_interests(db)
        return [
            TravelInterestResponse(id=r.id, slug=r.slug, label=r.label) for r in rows
        ]

    def detach_my_avatar(
        self, db: Session, principal: AuthPrincipal
    ) -> ProfileResponse:
        require_active_account(principal)
        profile = self.repo.get_by_user_id(db, principal.user_id)
        if profile is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Profile not initialized.",
            )

        try:
            updated = self.repo.detach_avatar(db, profile=profile)
            db.commit()
        except OptimisticConcurrencyError as exc:
            db.rollback()
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=str(exc),
            ) from exc

        self.cache.delete(vibe_card_cache_key(principal.user_id))
        return _to_profile_response(updated, self.media_validator)
