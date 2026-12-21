"""Feature 05 — Join Requests and Participant Management SQLAlchemy models.

Owns: erand_memberships, erand_capacity_state, membership_events.
"""

from datetime import datetime
from typing import Any
from uuid import UUID

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    String,
    func,
    text,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.dialects.postgresql import UUID as PG_UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.shared.database import Base, TimestampMixin, UUIDPrimaryKeyMixin

ACTIVE_MEMBERSHIP_STATUSES = (
    "PENDING_REVIEW",
    "PAYMENT_PENDING",
    "CONFIRMED",
    "WAITLISTED",
    "WAITLIST_OFFERED",
)

TERMINAL_MEMBERSHIP_STATUSES = (
    "REJECTED",
    "WITHDRAWN",
    "EXPIRED",
    "CANCELLED_BY_HOST",
    "REMOVED",
)

MEMBERSHIP_STATUSES = ACTIVE_MEMBERSHIP_STATUSES + TERMINAL_MEMBERSHIP_STATUSES
ACTOR_TYPES = ("EXPLORER", "HOST", "ADMIN", "SYSTEM")


class ErandMembership(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    """Single lifecycle record per user application/participation on an Erand."""

    __tablename__ = "erand_memberships"
    __table_args__ = (
        CheckConstraint(f"status IN {MEMBERSHIP_STATUSES}", name="status_valid"),
        CheckConstraint("version >= 1", name="version_positive"),
        Index(
            "uq_erand_memberships_active_user",
            "erand_id",
            "user_id",
            unique=True,
            postgresql_where=text(f"status IN {ACTIVE_MEMBERSHIP_STATUSES}"),
        ),
        Index(
            "uq_erand_memberships_client_request_key",
            "user_id",
            "client_request_key",
            unique=True,
            postgresql_where=text("client_request_key IS NOT NULL"),
        ),
        Index("ix_erand_memberships_fifo_inbox", "erand_id", "status", "requested_at", "id"),
        Index(
            "ix_erand_memberships_hold_expiry",
            "status",
            "hold_expires_at",
            postgresql_where=text("status = 'PAYMENT_PENDING'"),
        ),
        Index(
            "ix_erand_memberships_offer_expiry",
            "status",
            "offer_expires_at",
            postgresql_where=text("status = 'WAITLIST_OFFERED'"),
        ),
        Index("ix_erand_memberships_user_dashboard", "user_id", "status", "requested_at"),
    )

    erand_id: Mapped[UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("erands.id", ondelete="RESTRICT"),
        nullable=False,
    )
    user_id: Mapped[UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="RESTRICT"),
        nullable=False,
    )
    status: Mapped[str] = mapped_column(
        String(32),
        nullable=False,
        default="PENDING_REVIEW",
        server_default="PENDING_REVIEW",
    )
    requested_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
    )
    decided_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    decided_by_user_id: Mapped[UUID | None] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
    )
    hold_expires_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )
    payment_due_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )
    offered_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    offer_expires_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )
    waitlist_opt_in: Mapped[bool] = mapped_column(
        Boolean,
        nullable=False,
        default=False,
        server_default="false",
    )
    # External reference from Feature 06/07; no payment ledger stored here.
    payment_requirement_ref: Mapped[str | None] = mapped_column(String(128), nullable=True)
    client_request_key: Mapped[UUID | None] = mapped_column(PG_UUID(as_uuid=True), nullable=True)
    version: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
        default=1,
        server_default="1",
    )


class ErandCapacityState(Base):
    """Per-Erand occupancy row serializing concurrent slot allocation transactions."""

    __tablename__ = "erand_capacity_state"
    __table_args__ = (
        CheckConstraint("capacity_limit > 0", name="capacity_limit_positive"),
        CheckConstraint("source_erand_version >= 1", name="source_erand_version_positive"),
        CheckConstraint("confirmed_count >= 0", name="confirmed_count_non_negative"),
        CheckConstraint("held_count >= 0", name="held_count_non_negative"),
        CheckConstraint(
            "confirmed_count + held_count <= capacity_limit",
            name="occupancy_within_capacity",
        ),
    )

    erand_id: Mapped[UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("erands.id", ondelete="RESTRICT"),
        primary_key=True,
    )
    capacity_limit: Mapped[int] = mapped_column(Integer, nullable=False)
    source_erand_version: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
        default=1,
        server_default="1",
    )
    confirmed_count: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
        default=0,
        server_default="0",
    )
    held_count: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
        default=0,
        server_default="0",
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
        onupdate=func.now(),
    )
    reconciled_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)


class MembershipEvent(UUIDPrimaryKeyMixin, Base):
    """Append-only event history for membership lifecycle transitions."""

    __tablename__ = "membership_events"
    __table_args__ = (
        CheckConstraint(
            f"from_status IS NULL OR from_status IN {MEMBERSHIP_STATUSES}",
            name="from_status_valid",
        ),
        CheckConstraint(f"to_status IN {MEMBERSHIP_STATUSES}", name="to_status_valid"),
        CheckConstraint(f"actor_type IN {ACTOR_TYPES}", name="actor_type_valid"),
        Index(
            "uq_membership_events_source_event_id",
            "source_event_id",
            unique=True,
            postgresql_where=text("source_event_id IS NOT NULL"),
        ),
        Index("ix_membership_events_membership_occurred", "membership_id", "occurred_at"),
    )

    membership_id: Mapped[UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("erand_memberships.id", ondelete="RESTRICT"),
        nullable=False,
    )
    from_status: Mapped[str | None] = mapped_column(String(32), nullable=True)
    to_status: Mapped[str] = mapped_column(String(32), nullable=False)
    actor_user_id: Mapped[UUID | None] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
    )
    actor_type: Mapped[str] = mapped_column(String(24), nullable=False)
    reason_code: Mapped[str | None] = mapped_column(String(64), nullable=True)
    source_event_id: Mapped[str | None] = mapped_column(String(128), nullable=True)
    occurred_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
    )
    metadata_json: Mapped[dict[str, Any] | None] = mapped_column(JSONB, nullable=True)
