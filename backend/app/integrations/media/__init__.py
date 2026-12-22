"""Shared media asset validation interface for Feature 02 avatars.

Feature 13 / shared media adapter owns the concrete `MediaAssetValidator` implementation.
"""

from dataclasses import dataclass
from typing import Literal, Protocol
from uuid import UUID

MediaAssetStatus = Literal["PENDING", "READY", "APPROVED", "REJECTED"]

DEFAULT_AVATAR_URL = "/assets/default-avatar.svg"


@dataclass(frozen=True)
class MediaAssetRecord:
    """Metadata for a stored media asset."""

    media_id: UUID
    owner_user_id: UUID
    status: MediaAssetStatus
    url: str


class MediaValidationError(ValueError):
    """Raised when a media asset is missing, unapproved, or owned by another user."""


class MediaAssetValidator(Protocol):
    """Interface for validating media asset ownership and readiness."""

    def validate_avatar_asset(self, media_id: UUID, owner_user_id: UUID) -> str: ...

    def resolve_avatar_url(self, media_id: UUID | None) -> str: ...
