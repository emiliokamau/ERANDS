"""SQLAlchemy models owned by Feature 02 (User Profiles & Vibe Cards)."""

from datetime import UTC, datetime
from uuid import UUID, uuid4

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    String,
    Uuid,
    text,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.shared.database import Base


class TravelInterest(Base):
    """Curated travel interest catalogue."""

    __tablename__ = "travel_interests"

    id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid4)
    slug: Mapped[str] = mapped_column(String(60), unique=True, nullable=False)
    label: Mapped[str] = mapped_column(String(60), nullable=False)
    active: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=True, server_default=text("true")
    )


class ProfileInterest(Base):
    """Join table linking a user profile to selected travel interests."""

    __tablename__ = "profile_interests"
    __table_args__ = (
        Index("ix_profile_interests_interest_id", "interest_id"),
    )

    profile_id: Mapped[UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("user_profiles.id", ondelete="CASCADE"),
        primary_key=True,
    )
    interest_id: Mapped[UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("travel_interests.id", ondelete="RESTRICT"),
        primary_key=True,
    )

    interest: Mapped[TravelInterest] = relationship("TravelInterest", lazy="joined")


class UserProfile(Base):
    """Public-safe user profile owned by Feature 02.

    Excludes date_of_birth (OPEN-002), KYC/verification columns, and
    reliability_score (DRIFT-001).
    """

    __tablename__ = "user_profiles"
    __table_args__ = (
        CheckConstraint(
            "profile_visibility IN ('MEMBERS_ONLY', 'PRIVATE')",
            name="ck_user_profiles_visibility_valid",
        ),
        CheckConstraint("version >= 1", name="ck_user_profiles_version_positive"),
        Index(
            "ix_user_profiles_county_code_not_null",
            "county_code",
            postgresql_where=text("county_code IS NOT NULL"),
        ),
    )

    id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid4)
    user_id: Mapped[UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("users.id", ondelete="RESTRICT"),
        unique=True,
        nullable=False,
    )
    display_name: Mapped[str] = mapped_column(String(50), nullable=False)
    bio: Mapped[str | None] = mapped_column(String(240), nullable=True)
    avatar_media_id: Mapped[UUID | None] = mapped_column(
        Uuid(as_uuid=True), nullable=True
    )
    county_code: Mapped[str | None] = mapped_column(String(10), nullable=True)
    locality: Mapped[str | None] = mapped_column(String(80), nullable=True)
    profile_visibility: Mapped[str] = mapped_column(
        String(24),
        nullable=False,
        default="MEMBERS_ONLY",
        server_default=text("'MEMBERS_ONLY'"),
    )
    show_age: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=False, server_default=text("false")
    )
    show_location: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=False, server_default=text("false")
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(UTC),
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(UTC),
        onupdate=lambda: datetime.now(UTC),
    )
    version: Mapped[int] = mapped_column(
        Integer, nullable=False, default=1, server_default=text("1")
    )

    profile_interests: Mapped[list[ProfileInterest]] = relationship(
        "ProfileInterest",
        cascade="all, delete-orphan",
        lazy="selectin",
    )
