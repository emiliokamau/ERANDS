"""Authentication principal contract for Erands feature modules.

Feature 01 (Auth) owns the concrete `get_current_principal` implementation.
Until Feature 01 is wired, `get_current_principal` fails closed with 501.
"""

from datetime import datetime
from typing import Literal
from uuid import UUID

from fastapi import HTTPException, status
from pydantic import BaseModel

AccountStatus = Literal["ACTIVE", "SUSPENDED", "CLOSED"]


class AuthPrincipal(BaseModel):
    """Authenticated caller principal passed into feature modules."""

    user_id: UUID
    account_status: AccountStatus = "ACTIVE"
    phone_verified_at: datetime | None = None


def get_current_principal() -> AuthPrincipal:
    """Resolve the current caller principal (fails closed until F01 integrates)."""
    raise HTTPException(
        status_code=status.HTTP_501_NOT_IMPLEMENTED,
        detail="Authentication is not yet integrated (Feature 01 pending).",
    )
