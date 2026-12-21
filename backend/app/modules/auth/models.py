"""Feature 01 — Registration and Authentication SQLAlchemy models.

Owns: users, user_identities, auth_sessions, auth_audit_events.
"""

from datetime import datetime
from uuid import UUID

from sqlalchemy import CheckConstraint, DateTime, ForeignKey, Index, String, UniqueConstraint, func
from sqlalchemy.dialects.postgresql import UUID as PG_UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.shared.database import Base, TimestampMixin, UUIDPrimaryKeyMixin

ACCOUNT_STATUSES = (
    "PENDING_PHONE_VERIFICATION",
    "ACTIVE",
    "SUSPENDED",
    "CLOSED",
)


class User(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    """Core ERANDS user account (Feature 01 source of truth)."""

    __tablename__ = "users"
    __table_args__ = (
        CheckConstraint(
            f"account_status IN {ACCOUNT_STATUSES}",
            name="account_status_valid",
        ),
        CheckConstraint(
            r"phone_e164 IS NULL OR phone_e164 ~ '^\+[1-9][0-9]{6,14}$'",
            name="phone_e164_format",
        ),
        Index("ix_users_account_status", "account_status"),
    )

    phone_e164: Mapped[str | None] = mapped_column(String(20), nullable=True, unique=True)
    phone_verified_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )
    account_status: Mapped[str] = mapped_column(
        String(32),
        nullable=False,
        default="PENDING_PHONE_VERIFICATION",
        server_default="PENDING_PHONE_VERIFICATION",
    )
    last_login_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )

    identities: Mapped[list["UserIdentity"]] = relationship(
        back_populates="user",
        cascade="all, delete-orphan",
    )
    sessions: Mapped[list["AuthSession"]] = relationship(
        back_populates="user",
        cascade="all, delete-orphan",
    )


class UserIdentity(UUIDPrimaryKeyMixin, Base):
    """External identity provider account linked to an ERANDS user (e.g. Google)."""

    __tablename__ = "user_identities"
    __table_args__ = (
        UniqueConstraint(
            "provider",
            "provider_subject",
            name="uq_user_identities_provider_subject",
        ),
        CheckConstraint("length(btrim(provider)) > 0", name="provider_non_empty"),
        CheckConstraint("provider = lower(provider)", name="provider_lowercase"),
        CheckConstraint("length(btrim(provider_subject)) > 0", name="provider_subject_non_empty"),
        Index("ix_user_identities_user_id", "user_id"),
    )

    user_id: Mapped[UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
    )
    provider: Mapped[str] = mapped_column(String(32), nullable=False)
    provider_subject: Mapped[str] = mapped_column(String(255), nullable=False)
    provider_email: Mapped[str | None] = mapped_column(String(320), nullable=True)
    linked_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
    )

    user: Mapped["User"] = relationship(back_populates="identities")


class AuthSession(UUIDPrimaryKeyMixin, Base):
    """Refresh session record storing only a one-way hash of the refresh token."""

    __tablename__ = "auth_sessions"
    __table_args__ = (
        Index("ix_auth_sessions_user_id", "user_id"),
        Index("ix_auth_sessions_token_family_id", "token_family_id"),
        Index("ix_auth_sessions_expires_at", "expires_at"),
        Index("ix_auth_sessions_user_revoked", "user_id", "revoked_at"),
    )

    user_id: Mapped[UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
    )
    refresh_token_hash: Mapped[str] = mapped_column(String(128), nullable=False, unique=True)
    token_family_id: Mapped[UUID] = mapped_column(PG_UUID(as_uuid=True), nullable=False)
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    last_used_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    revoked_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
    )

    user: Mapped["User"] = relationship(back_populates="sessions")


class AuthAuditEvent(UUIDPrimaryKeyMixin, Base):
    """Append-oriented authentication audit trail (no OTPs, tokens, or secrets)."""

    __tablename__ = "auth_audit_events"
    __table_args__ = (
        CheckConstraint("length(btrim(event_type)) > 0", name="event_type_non_empty"),
        Index("ix_auth_audit_events_user_occurred", "user_id", "occurred_at"),
        Index("ix_auth_audit_events_event_type_occurred", "event_type", "occurred_at"),
    )

    user_id: Mapped[UUID | None] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
    )
    event_type: Mapped[str] = mapped_column(String(64), nullable=False)
    occurred_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
    )
    source_reference: Mapped[str | None] = mapped_column(String(128), nullable=True)
