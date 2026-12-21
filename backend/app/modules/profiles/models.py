"""Feature 02 — User Profiles and Vibe Cards SQLAlchemy models.

Owns: user_profiles, travel_interests, profile_interests.
"""

from datetime import date, datetime
from uuid import UUID

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    Date,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    String,
    func,
)
from sqlalchemy.dialects.postgresql import UUID as PG_UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.shared.database import Base, TimestampMixin, UUIDPrimaryKeyMixin

PROFILE_VISIBILITIES = ("MEMBERS_ONLY", "PRIVATE")


class UserProfile(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    """Traveler-facing profile (1:1 with Feature 01 users)."""

    __tablename__ = "user_profiles"
    __table_args__ = (
        CheckConstraint(
            "length(btrim(display_name)) BETWEEN 2 AND 50",
            name="display_name_length",
        ),
        CheckConstraint(
            f"profile_visibility IN {PROFILE_VISIBILITIES}",
            name="profile_visibility_valid",
        ),
        CheckConstraint("version >= 1", name="version_positive"),
        Index("ix_user_profiles_county_code", "county_code"),
    )

    user_id: Mapped[UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="RESTRICT"),
        nullable=False,
        unique=True,
    )
    display_name: Mapped[str] = mapped_column(String(50), nullable=False)
    bio: Mapped[str | None] = mapped_column(String(240), nullable=True)
    # Logical reference to shared media asset (verified at service layer).
    avatar_media_id: Mapped[UUID | None] = mapped_column(PG_UUID(as_uuid=True), nullable=True)
    # Conditional/private field; never returned directly in public Vibe Cards.
    date_of_birth: Mapped[date | None] = mapped_column(Date, nullable=True)
    county_code: Mapped[str | None] = mapped_column(String(10), nullable=True)
    locality: Mapped[str | None] = mapped_column(String(80), nullable=True)
    profile_visibility: Mapped[str] = mapped_column(
        String(24),
        nullable=False,
        default="MEMBERS_ONLY",
        server_default="MEMBERS_ONLY",
    )
    show_age: Mapped[bool] = mapped_column(
        Boolean,
        nullable=False,
        default=False,
        server_default="false",
    )
    show_location: Mapped[bool] = mapped_column(
        Boolean,
        nullable=False,
        default=False,
        server_default="false",
    )
    version: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
        default=1,
        server_default="1",
    )

    profile_interests: Mapped[list["ProfileInterest"]] = relationship(
        back_populates="profile",
        cascade="all, delete-orphan",
    )


class TravelInterest(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    """Controlled catalogue of travel interest tags."""

    __tablename__ = "travel_interests"
    __table_args__ = (
        CheckConstraint("length(btrim(slug)) > 0", name="slug_non_empty"),
        CheckConstraint("slug = lower(slug)", name="slug_lowercase"),
        CheckConstraint("length(btrim(label)) > 0", name="label_non_empty"),
        Index("ix_travel_interests_active", "active"),
    )

    slug: Mapped[str] = mapped_column(String(60), nullable=False, unique=True)
    label: Mapped[str] = mapped_column(String(60), nullable=False)
    active: Mapped[bool] = mapped_column(
        Boolean,
        nullable=False,
        default=True,
        server_default="true",
    )


class ProfileInterest(Base):
    """Association table linking user profiles and selected travel interests."""

    __tablename__ = "profile_interests"
    __table_args__ = (Index("ix_profile_interests_interest_id", "interest_id"),)

    profile_id: Mapped[UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("user_profiles.id", ondelete="CASCADE"),
        primary_key=True,
    )
    interest_id: Mapped[UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("travel_interests.id", ondelete="RESTRICT"),
        primary_key=True,
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
    )

    profile: Mapped["UserProfile"] = relationship(back_populates="profile_interests")
    interest: Mapped["TravelInterest"] = relationship()
