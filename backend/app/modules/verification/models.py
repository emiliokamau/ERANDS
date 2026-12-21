"""Feature 03 — Phone and Identity Verification SQLAlchemy models.

Owns: verification_cases, identity_verification_status, verification_events,
verification_notice_records, verification_consent_records,
provider_webhook_inbox, verification_review_actions.

Note: Raw ID/passport images, selfie videos, biometric templates, and full
provider PII payloads must NOT be persisted in these tables.
"""

from datetime import datetime
from uuid import UUID

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
    UniqueConstraint,
    func,
    text,
)
from sqlalchemy.dialects.postgresql import UUID as PG_UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.shared.database import Base, TimestampMixin, UUIDPrimaryKeyMixin

VERIFICATION_STATUSES = (
    "NOT_STARTED",
    "NOTICE_REQUIRED",
    "INITIATING",
    "CAPTURE_IN_PROGRESS",
    "SUBMITTED",
    "PENDING_PROVIDER",
    "UNDER_REVIEW",
    "RETRY_REQUIRED",
    "APPROVED",
    "REJECTED",
    "EXPIRED",
    "CANCELLED",
    "TECHNICAL_FAILURE",
)

DOCUMENT_TYPES = ("NATIONAL_ID", "PASSPORT")
EVENT_SOURCES = ("USER", "SYSTEM", "PROVIDER", "REVIEWER")
CONSENT_ACTIONS = ("GRANTED", "DECLINED", "WITHDRAWN")
WEBHOOK_PROCESSING_STATES = ("RECEIVED", "PROCESSED", "IGNORED", "FAILED")
REVIEW_DECISIONS = ("APPROVED", "REJECTED", "RETRY_REQUIRED", "ESCALATED", "REVOKED")


class VerificationCase(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    """One Tier 2 identity-verification attempt or provider job."""

    __tablename__ = "verification_cases"
    __table_args__ = (
        CheckConstraint("attempt_number >= 1", name="attempt_number_positive"),
        CheckConstraint(f"status IN {VERIFICATION_STATUSES}", name="status_valid"),
        CheckConstraint(f"document_type IN {DOCUMENT_TYPES}", name="document_type_valid"),
        CheckConstraint("length(btrim(provider_key)) > 0", name="provider_key_non_empty"),
        CheckConstraint("length(btrim(country_code)) BETWEEN 2 AND 3", name="country_code_valid"),
        Index(
            "uq_verification_cases_provider_ref",
            "provider_key",
            "provider_case_ref",
            unique=True,
            postgresql_where=text("provider_case_ref IS NOT NULL"),
        ),
        Index("ix_verification_cases_user_created", "user_id", "created_at"),
        Index("ix_verification_cases_status", "status"),
    )

    user_id: Mapped[UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="RESTRICT"),
        nullable=False,
    )
    attempt_number: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
        default=1,
        server_default="1",
    )
    provider_key: Mapped[str] = mapped_column(String(64), nullable=False)
    provider_case_ref: Mapped[str | None] = mapped_column(String(128), nullable=True)
    document_type: Mapped[str] = mapped_column(String(32), nullable=False)
    country_code: Mapped[str] = mapped_column(
        String(3),
        nullable=False,
        default="KE",
        server_default="KE",
    )
    status: Mapped[str] = mapped_column(
        String(32),
        nullable=False,
        default="INITIATING",
        server_default="INITIATING",
    )
    adult_eligibility_passed: Mapped[bool | None] = mapped_column(Boolean, nullable=True)
    reason_code: Mapped[str | None] = mapped_column(String(64), nullable=True)
    requested_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
    )
    submitted_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    decided_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)


class IdentityVerificationStatus(Base):
    """Authoritative current normalized Tier 2 status projection per user."""

    __tablename__ = "identity_verification_status"
    __table_args__ = (
        CheckConstraint(
            f"current_status IN {VERIFICATION_STATUSES}",
            name="current_status_valid",
        ),
        Index("ix_identity_verification_status_current_status", "current_status"),
    )

    user_id: Mapped[UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="RESTRICT"),
        primary_key=True,
    )
    current_status: Mapped[str] = mapped_column(
        String(32),
        nullable=False,
        default="NOT_STARTED",
        server_default="NOT_STARTED",
    )
    current_case_id: Mapped[UUID | None] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("verification_cases.id", ondelete="SET NULL"),
        nullable=True,
    )
    adult_eligibility_passed: Mapped[bool | None] = mapped_column(Boolean, nullable=True)
    verified_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    expires_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    revoked_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
        onupdate=func.now(),
    )


class VerificationEvent(UUIDPrimaryKeyMixin, Base):
    """Append-only history of verification case transitions and provider events."""

    __tablename__ = "verification_events"
    __table_args__ = (
        CheckConstraint(f"event_source IN {EVENT_SOURCES}", name="event_source_valid"),
        CheckConstraint(
            f"normalized_status IN {VERIFICATION_STATUSES}",
            name="normalized_status_valid",
        ),
        Index(
            "uq_verification_events_provider_event",
            "provider_key",
            "provider_event_id",
            unique=True,
            postgresql_where=text("provider_key IS NOT NULL AND provider_event_id IS NOT NULL"),
        ),
        Index("ix_verification_events_case_occurred", "case_id", "occurred_at"),
    )

    case_id: Mapped[UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("verification_cases.id", ondelete="RESTRICT"),
        nullable=False,
    )
    provider_key: Mapped[str | None] = mapped_column(String(64), nullable=True)
    event_source: Mapped[str] = mapped_column(String(32), nullable=False)
    event_type: Mapped[str] = mapped_column(String(64), nullable=False)
    normalized_status: Mapped[str] = mapped_column(String(32), nullable=False)
    provider_event_id: Mapped[str | None] = mapped_column(String(128), nullable=True)
    occurred_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
    )
    processed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)


class VerificationNoticeRecord(UUIDPrimaryKeyMixin, Base):
    """Evidence that the user was shown the privacy/verification notice."""

    __tablename__ = "verification_notice_records"
    __table_args__ = (
        Index("ix_verification_notice_records_user_shown", "user_id", "shown_at"),
        Index("ix_verification_notice_records_case_id", "case_id"),
    )

    user_id: Mapped[UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="RESTRICT"),
        nullable=False,
    )
    case_id: Mapped[UUID | None] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("verification_cases.id", ondelete="SET NULL"),
        nullable=True,
    )
    notice_version: Mapped[str] = mapped_column(String(32), nullable=False)
    purposes: Mapped[str] = mapped_column(Text, nullable=False)
    provider_disclosure: Mapped[str] = mapped_column(Text, nullable=False)
    language: Mapped[str] = mapped_column(
        String(16),
        nullable=False,
        default="en",
        server_default="en",
    )
    content_hash: Mapped[str] = mapped_column(String(128), nullable=False)
    shown_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
    )


class VerificationConsentRecord(UUIDPrimaryKeyMixin, Base):
    """Audit record for verification consent actions and legal basis."""

    __tablename__ = "verification_consent_records"
    __table_args__ = (
        CheckConstraint(f"consent_action IN {CONSENT_ACTIONS}", name="consent_action_valid"),
        Index("ix_verification_consent_records_user_captured", "user_id", "captured_at"),
        Index("ix_verification_consent_records_case_id", "case_id"),
    )

    user_id: Mapped[UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="RESTRICT"),
        nullable=False,
    )
    case_id: Mapped[UUID | None] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("verification_cases.id", ondelete="SET NULL"),
        nullable=True,
    )
    consent_purpose: Mapped[str] = mapped_column(String(64), nullable=False)
    consent_action: Mapped[str] = mapped_column(String(32), nullable=False)
    legal_basis: Mapped[str] = mapped_column(String(64), nullable=False)
    notice_version: Mapped[str] = mapped_column(String(32), nullable=False)
    captured_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
    )
    withdrawn_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    evidence_hash: Mapped[str] = mapped_column(String(128), nullable=False)


class ProviderWebhookInbox(UUIDPrimaryKeyMixin, Base):
    """Durable, idempotent inbox for signed KYC provider callbacks."""

    __tablename__ = "provider_webhook_inbox"
    __table_args__ = (
        UniqueConstraint(
            "provider_key",
            "provider_event_key",
            name="uq_provider_webhook_inbox_provider_event_key",
        ),
        CheckConstraint(
            f"processing_state IN {WEBHOOK_PROCESSING_STATES}",
            name="processing_state_valid",
        ),
        Index("ix_provider_webhook_inbox_state_received", "processing_state", "received_at"),
    )

    provider_key: Mapped[str] = mapped_column(String(64), nullable=False)
    provider_event_key: Mapped[str] = mapped_column(String(128), nullable=False)
    provider_case_ref: Mapped[str | None] = mapped_column(String(128), nullable=True)
    payload_digest: Mapped[str] = mapped_column(String(128), nullable=False)
    signature_valid: Mapped[bool] = mapped_column(Boolean, nullable=False)
    received_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
    )
    processing_state: Mapped[str] = mapped_column(
        String(32),
        nullable=False,
        default="RECEIVED",
        server_default="RECEIVED",
    )
    processed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    error_code: Mapped[str | None] = mapped_column(String(64), nullable=True)


class VerificationReviewAction(UUIDPrimaryKeyMixin, Base):
    """Append-only manual review decisions for verification cases."""

    __tablename__ = "verification_review_actions"
    __table_args__ = (
        CheckConstraint(f"decision IN {REVIEW_DECISIONS}", name="decision_valid"),
        Index("ix_verification_review_actions_case_created", "case_id", "created_at"),
        Index("ix_verification_review_actions_reviewer", "reviewer_user_id"),
    )

    case_id: Mapped[UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("verification_cases.id", ondelete="RESTRICT"),
        nullable=False,
    )
    reviewer_user_id: Mapped[UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="RESTRICT"),
        nullable=False,
    )
    decision: Mapped[str] = mapped_column(String(32), nullable=False)
    reason_code: Mapped[str] = mapped_column(String(64), nullable=False)
    notes_reference: Mapped[str | None] = mapped_column(String(255), nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
    )
