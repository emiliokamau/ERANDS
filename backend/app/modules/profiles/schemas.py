"""Pydantic request and response schemas for Feature 02 (Profiles & Vibe Cards)."""

from datetime import datetime
import re
from typing import Any, Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, field_validator

from app.integrations.verification import VerificationBadge

ProfileVisibility = Literal["MEMBERS_ONLY", "PRIVATE"]

_HTML_TAG_PATTERN = re.compile(r"<\s*/?\s*[a-zA-Z!][^>]*>")


def _validate_plain_text(value: str | None, *, field_name: str) -> str | None:
    if value is None:
        return None
    trimmed = value.strip()
    if _HTML_TAG_PATTERN.search(trimmed):
        raise ValueError(f"{field_name} must be plain text without raw HTML.")
    return trimmed


class InitializeProfileRequest(BaseModel):
    """Idempotent profile initialization payload."""

    model_config = ConfigDict(extra="forbid")

    display_name: str = Field(..., min_length=2, max_length=50)
    bio: str | None = Field(default=None, max_length=240)
    county_code: str | None = Field(default=None, max_length=10)
    locality: str | None = Field(default=None, max_length=80)
    profile_visibility: ProfileVisibility = "MEMBERS_ONLY"
    show_age: bool = False
    show_location: bool = False

    @field_validator("display_name")
    @classmethod
    def _validate_display_name(cls, v: str) -> str:
        cleaned = _validate_plain_text(v, field_name="display_name")
        assert cleaned is not None
        if len(cleaned) < 2 or len(cleaned) > 50:
            raise ValueError("display_name must be between 2 and 50 characters.")
        return cleaned

    @field_validator("bio")
    @classmethod
    def _validate_bio(cls, v: str | None) -> str | None:
        cleaned = _validate_plain_text(v, field_name="bio")
        if cleaned is not None and len(cleaned) > 240:
            raise ValueError("bio must be at most 240 characters.")
        return cleaned

    @field_validator("locality")
    @classmethod
    def _validate_locality(cls, v: str | None) -> str | None:
        return _validate_plain_text(v, field_name="locality")

    @field_validator("county_code")
    @classmethod
    def _validate_county_code(cls, v: str | None) -> str | None:
        return v.strip() if v is not None else None


class UpdateProfileRequest(BaseModel):
    """Optimistic-concurrency profile update payload."""

    model_config = ConfigDict(extra="forbid")

    version: int = Field(..., ge=1)
    display_name: str | None = Field(default=None, min_length=2, max_length=50)
    bio: str | None = Field(default=None, max_length=240)
    avatar_media_id: UUID | None = None
    county_code: str | None = Field(default=None, max_length=10)
    locality: str | None = Field(default=None, max_length=80)
    profile_visibility: ProfileVisibility | None = None
    show_age: bool | None = None
    show_location: bool | None = None

    @field_validator("display_name")
    @classmethod
    def _validate_display_name(cls, v: str | None) -> str | None:
        if v is None:
            return None
        cleaned = _validate_plain_text(v, field_name="display_name")
        assert cleaned is not None
        if len(cleaned) < 2 or len(cleaned) > 50:
            raise ValueError("display_name must be between 2 and 50 characters.")
        return cleaned

    @field_validator("bio")
    @classmethod
    def _validate_bio(cls, v: str | None) -> str | None:
        cleaned = _validate_plain_text(v, field_name="bio")
        if cleaned is not None and len(cleaned) > 240:
            raise ValueError("bio must be at most 240 characters.")
        return cleaned

    @field_validator("locality")
    @classmethod
    def _validate_locality(cls, v: str | None) -> str | None:
        return _validate_plain_text(v, field_name="locality")

    @field_validator("county_code")
    @classmethod
    def _validate_county_code(cls, v: str | None) -> str | None:
        return v.strip() if v is not None else None


class ReplaceInterestsRequest(BaseModel):
    """Atomic full-replacement of profile travel interests (0-10 active IDs)."""

    model_config = ConfigDict(extra="forbid")

    interest_ids: list[UUID] = Field(..., max_length=10)

    @field_validator("interest_ids")
    @classmethod
    def _validate_unique_interests(cls, v: list[UUID]) -> list[UUID]:
        if len(v) > 10:
            raise ValueError("At most 10 travel interests may be selected.")
        if len(set(v)) != len(v):
            raise ValueError("Duplicate interest_ids are not allowed.")
        return v


class TravelInterestResponse(BaseModel):
    """Public travel interest item."""

    id: UUID
    slug: str
    label: str


class ProfileResponse(BaseModel):
    """Owner-facing profile representation."""

    id: UUID
    user_id: UUID
    display_name: str
    bio: str | None
    avatar_media_id: UUID | None
    avatar_url: str
    county_code: str | None
    locality: str | None
    profile_visibility: ProfileVisibility
    show_age: bool
    show_location: bool
    interests: list[TravelInterestResponse]
    version: int
    created_at: datetime
    updated_at: datetime


class PublicLocation(BaseModel):
    """Public-safe coarse location (never street address or coordinates)."""

    county_code: str | None = None
    locality: str | None = None


class PublicVibeCardResponse(BaseModel):
    """Public-safe Vibe Card projection.

    Never includes DOB, phone, email, National ID, selfie URLs, exact address,
    or reliability_score.
    """

    user_id: UUID
    display_name: str
    bio: str | None
    avatar_url: str
    verification_badge: VerificationBadge
    interests: list[TravelInterestResponse]
    location: PublicLocation | None = None
    age_display: int | None = None
    completed_trips_count: int = 0
    allowed_trips: list[dict[str, Any]] = Field(default_factory=list)
    profile_visibility: ProfileVisibility
