"""Feature 04 — Erand Creation and Discovery SQLAlchemy models.

Owns: erand_categories, erands, erand_media, erand_status_history.

Note: Plain latitude/longitude NUMERIC(9,6) columns are used so the initial
schema runs on standard PostgreSQL 16 without requiring PostGIS. A PostGIS
``geography(POINT, 4326)`` column and GiST index can be added in a dedicated
migration when nearby radius search is enabled.
"""

from datetime import datetime
from decimal import Decimal
from uuid import UUID

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    Computed,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    Numeric,
    SmallInteger,
    String,
    Text,
    UniqueConstraint,
    func,
    text,
)
from sqlalchemy.dialects.postgresql import TSVECTOR
from sqlalchemy.dialects.postgresql import UUID as PG_UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.shared.database import Base, TimestampMixin, UUIDPrimaryKeyMixin

ERAND_STATUSES = ("DRAFT", "PUBLISHED", "UNPUBLISHED", "CANCELLED", "ARCHIVED")
ERAND_VISIBILITIES = ("PUBLIC", "PRIVATE")
APPROVAL_MODES = ("HOST_REVIEW", "AUTO_APPROVE")
ERAND_MEDIA_ROLES = ("COVER", "GALLERY")


class ErandCategory(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    """Normalized trip category catalogue for Erand listings."""

    __tablename__ = "erand_categories"
    __table_args__ = (
        CheckConstraint("length(btrim(name)) > 0", name="name_non_empty"),
        CheckConstraint("length(btrim(slug)) > 0", name="slug_non_empty"),
        CheckConstraint("slug = lower(slug)", name="slug_lowercase"),
        Index("ix_erand_categories_active_sort", "active", "sort_order"),
    )

    name: Mapped[str] = mapped_column(String(80), nullable=False)
    slug: Mapped[str] = mapped_column(String(80), nullable=False, unique=True)
    active: Mapped[bool] = mapped_column(
        Boolean,
        nullable=False,
        default=True,
        server_default="true",
    )
    sort_order: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
        default=0,
        server_default="0",
    )


class Erand(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    """Core hosted Erand listing and lifecycle record."""

    __tablename__ = "erands"
    __table_args__ = (
        CheckConstraint("capacity_limit > 0", name="capacity_limit_positive"),
        CheckConstraint("end_at > start_at", name="end_after_start"),
        CheckConstraint("length(btrim(title)) BETWEEN 1 AND 120", name="title_length"),
        CheckConstraint("length(btrim(summary)) BETWEEN 1 AND 200", name="summary_length"),
        CheckConstraint(f"status IN {ERAND_STATUSES}", name="status_valid"),
        CheckConstraint(f"visibility IN {ERAND_VISIBILITIES}", name="visibility_valid"),
        CheckConstraint(f"approval_mode IN {APPROVAL_MODES}", name="approval_mode_valid"),
        CheckConstraint("version >= 1", name="version_positive"),
        CheckConstraint(
            "latitude IS NULL OR (latitude >= -90 AND latitude <= 90)",
            name="latitude_range",
        ),
        CheckConstraint(
            "longitude IS NULL OR (longitude >= -180 AND longitude <= 180)",
            name="longitude_range",
        ),
        CheckConstraint(
            "(latitude IS NULL) = (longitude IS NULL)",
            name="lat_lng_paired",
        ),
        CheckConstraint(
            "length(btrim(country_code)) BETWEEN 2 AND 3",
            name="country_code_valid",
        ),
        Index(
            "ix_erands_public_upcoming_feed",
            "start_at",
            "published_at",
            postgresql_where=text("status = 'PUBLISHED' AND visibility = 'PUBLIC'"),
        ),
        Index("ix_erands_category_start", "category_id", "start_at"),
        Index("ix_erands_locality_start", "county", "city", "start_at"),
        Index("ix_erands_host_updated", "host_user_id", "updated_at"),
        Index("ix_erands_search_vector", "search_vector", postgresql_using="gin"),
    )

    host_user_id: Mapped[UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="RESTRICT"),
        nullable=False,
    )
    category_id: Mapped[UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("erand_categories.id", ondelete="RESTRICT"),
        nullable=False,
    )
    title: Mapped[str] = mapped_column(String(120), nullable=False)
    summary: Mapped[str] = mapped_column(String(200), nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=False)
    destination_name: Mapped[str] = mapped_column(String(160), nullable=False)
    destination_address: Mapped[str | None] = mapped_column(String(255), nullable=True)
    county: Mapped[str] = mapped_column(String(80), nullable=False)
    city: Mapped[str] = mapped_column(String(80), nullable=False)
    country_code: Mapped[str] = mapped_column(
        String(3),
        nullable=False,
        default="KE",
        server_default="KE",
    )
    latitude: Mapped[Decimal | None] = mapped_column(Numeric(9, 6), nullable=True)
    longitude: Mapped[Decimal | None] = mapped_column(Numeric(9, 6), nullable=True)
    timezone: Mapped[str] = mapped_column(
        String(64),
        nullable=False,
        default="Africa/Nairobi",
        server_default="Africa/Nairobi",
    )
    start_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    end_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    capacity_limit: Mapped[int] = mapped_column(Integer, nullable=False)
    approval_mode: Mapped[str] = mapped_column(
        String(24),
        nullable=False,
        default="HOST_REVIEW",
        server_default="HOST_REVIEW",
    )
    waitlist_enabled: Mapped[bool] = mapped_column(
        Boolean,
        nullable=False,
        default=False,
        server_default="false",
    )
    status: Mapped[str] = mapped_column(
        String(24),
        nullable=False,
        default="DRAFT",
        server_default="DRAFT",
    )
    visibility: Mapped[str] = mapped_column(
        String(24),
        nullable=False,
        default="PUBLIC",
        server_default="PUBLIC",
    )
    # Logical reference to Feature 06 budget record once specified.
    budget_ref: Mapped[UUID | None] = mapped_column(PG_UUID(as_uuid=True), nullable=True)
    version: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
        default=1,
        server_default="1",
    )
    published_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    search_vector: Mapped[str] = mapped_column(
        TSVECTOR,
        Computed(
            "to_tsvector('english', "
            "coalesce(title, '') || ' ' || "
            "coalesce(destination_name, '') || ' ' || "
            "coalesce(county, '') || ' ' || "
            "coalesce(city, '') || ' ' || "
            "coalesce(summary, '') || ' ' || "
            "coalesce(description, ''))",
            persisted=True,
        ),
        nullable=False,
    )

    category: Mapped["ErandCategory"] = relationship()
    media: Mapped[list["ErandMedia"]] = relationship(
        back_populates="erand",
        cascade="all, delete-orphan",
        order_by="ErandMedia.position",
    )


class ErandMedia(UUIDPrimaryKeyMixin, Base):
    """Ordered photo association linking an Erand to shared media assets (max 5)."""

    __tablename__ = "erand_media"
    __table_args__ = (
        UniqueConstraint("erand_id", "media_asset_id", name="uq_erand_media_erand_media_asset"),
        UniqueConstraint("erand_id", "position", name="uq_erand_media_erand_position"),
        CheckConstraint(f"role IN {ERAND_MEDIA_ROLES}", name="role_valid"),
        CheckConstraint("position BETWEEN 1 AND 5", name="position_range"),
        Index(
            "uq_erand_media_single_cover",
            "erand_id",
            unique=True,
            postgresql_where=text("role = 'COVER'"),
        ),
        Index("ix_erand_media_erand_position", "erand_id", "position"),
    )

    erand_id: Mapped[UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("erands.id", ondelete="CASCADE"),
        nullable=False,
    )
    # Logical reference to shared media integration asset.
    media_asset_id: Mapped[UUID] = mapped_column(PG_UUID(as_uuid=True), nullable=False)
    role: Mapped[str] = mapped_column(
        String(24),
        nullable=False,
        default="GALLERY",
        server_default="GALLERY",
    )
    position: Mapped[int] = mapped_column(SmallInteger, nullable=False)
    alt_text: Mapped[str | None] = mapped_column(String(200), nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
    )

    erand: Mapped["Erand"] = relationship(back_populates="media")


class ErandStatusHistory(UUIDPrimaryKeyMixin, Base):
    """Auditable status transition history for Erand listings."""

    __tablename__ = "erand_status_history"
    __table_args__ = (
        CheckConstraint(
            f"from_status IS NULL OR from_status IN {ERAND_STATUSES}",
            name="from_status_valid",
        ),
        CheckConstraint(f"to_status IN {ERAND_STATUSES}", name="to_status_valid"),
        Index("ix_erand_status_history_erand_occurred", "erand_id", "occurred_at"),
    )

    erand_id: Mapped[UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("erands.id", ondelete="CASCADE"),
        nullable=False,
    )
    from_status: Mapped[str | None] = mapped_column(String(24), nullable=True)
    to_status: Mapped[str] = mapped_column(String(24), nullable=False)
    actor_user_id: Mapped[UUID | None] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
    )
    reason: Mapped[str | None] = mapped_column(String(255), nullable=True)
    occurred_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
    )
