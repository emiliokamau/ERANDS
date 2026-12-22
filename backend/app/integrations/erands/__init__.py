"""Read-only trip history interface for Vibe Cards.

Features 04/05 (Erands & Participants) own the concrete `TripHistoryQuery` implementation.
"""

from typing import Any, Protocol
from uuid import UUID

from pydantic import BaseModel, Field


class TripHistorySummary(BaseModel):
    """Narrow read-only trip history projection for Vibe Cards."""

    completed_trips_count: int = 0
    allowed_trips: list[dict[str, Any]] = Field(default_factory=list)


class TripHistoryQuery(Protocol):
    """Interface for querying a user's public-safe trip history."""

    def get_trip_history(
        self, user_id: UUID, *, viewer_user_id: UUID | None = None
    ) -> TripHistorySummary: ...
