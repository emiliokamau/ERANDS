"""Authorization and visibility policy checks for Feature 02."""

from uuid import UUID

from fastapi import HTTPException, status

from app.core.auth import AuthPrincipal


def require_active_account(principal: AuthPrincipal) -> AuthPrincipal:
    """Ensure the authenticated caller has an ACTIVE account."""
    if principal.account_status != "ACTIVE":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Account is not active.",
        )
    return principal


def assert_profile_owner(profile_user_id: UUID, principal: AuthPrincipal) -> None:
    """Ensure the caller owns the target profile."""
    require_active_account(principal)
    if profile_user_id != principal.user_id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only the profile owner may perform this action.",
        )


def assert_can_view_vibe_card(
    profile_user_id: UUID,
    profile_visibility: str,
    viewer: AuthPrincipal,
) -> None:
    """Enforce Vibe Card visibility rules BEFORE any Redis cache read."""
    require_active_account(viewer)
    if profile_visibility == "PRIVATE" and viewer.user_id != profile_user_id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="This profile is private.",
        )
