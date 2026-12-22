"""Feature 02: User Profiles, Travel Interests, and Profile Interests.

Revision ID: 0002_f02_user_profiles
Revises:
Create Date: 2026-12-20
"""

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision = "0002_f02_user_profiles"
# Set down_revision to Feature 01's initial `users` migration revision once merged.
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "user_profiles",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("user_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("display_name", sa.String(length=50), nullable=False),
        sa.Column("bio", sa.String(length=240), nullable=True),
        sa.Column("avatar_media_id", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column("county_code", sa.String(length=10), nullable=True),
        sa.Column("locality", sa.String(length=80), nullable=True),
        sa.Column(
            "profile_visibility",
            sa.String(length=24),
            nullable=False,
            server_default=sa.text("'MEMBERS_ONLY'"),
        ),
        sa.Column(
            "show_age",
            sa.Boolean(),
            nullable=False,
            server_default=sa.text("false"),
        ),
        sa.Column(
            "show_location",
            sa.Boolean(),
            nullable=False,
            server_default=sa.text("false"),
        ),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.text("now()"),
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.text("now()"),
        ),
        sa.Column(
            "version",
            sa.Integer(),
            nullable=False,
            server_default=sa.text("1"),
        ),
        sa.PrimaryKeyConstraint("id", name="pk_user_profiles"),
        sa.UniqueConstraint("user_id", name="uq_user_profiles_user_id"),
        sa.ForeignKeyConstraint(
            ["user_id"],
            ["users.id"],
            name="fk_user_profiles_user_id_users",
            ondelete="RESTRICT",
        ),
        sa.CheckConstraint(
            "char_length(btrim(display_name)) BETWEEN 2 AND 50",
            name="ck_user_profiles_display_name_trimmed_len",
        ),
        sa.CheckConstraint(
            "profile_visibility IN ('MEMBERS_ONLY', 'PRIVATE')",
            name="ck_user_profiles_visibility_valid",
        ),
        sa.CheckConstraint(
            "version >= 1",
            name="ck_user_profiles_version_positive",
        ),
    )

    op.create_index(
        "ix_user_profiles_county_code_not_null",
        "user_profiles",
        ["county_code"],
        unique=False,
        postgresql_where=sa.text("county_code IS NOT NULL"),
    )

    op.create_table(
        "travel_interests",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("slug", sa.String(length=60), nullable=False),
        sa.Column("label", sa.String(length=60), nullable=False),
        sa.Column(
            "active",
            sa.Boolean(),
            nullable=False,
            server_default=sa.text("true"),
        ),
        sa.PrimaryKeyConstraint("id", name="pk_travel_interests"),
        sa.UniqueConstraint("slug", name="uq_travel_interests_slug"),
    )

    op.create_table(
        "profile_interests",
        sa.Column("profile_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("interest_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.PrimaryKeyConstraint(
            "profile_id", "interest_id", name="pk_profile_interests"
        ),
        sa.ForeignKeyConstraint(
            ["profile_id"],
            ["user_profiles.id"],
            name="fk_profile_interests_profile_id",
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["interest_id"],
            ["travel_interests.id"],
            name="fk_profile_interests_interest_id",
            ondelete="RESTRICT",
        ),
    )

    op.create_index(
        "ix_profile_interests_interest_id",
        "profile_interests",
        ["interest_id"],
        unique=False,
    )


def downgrade() -> None:
    op.drop_index("ix_profile_interests_interest_id", table_name="profile_interests")
    op.drop_table("profile_interests")
    op.drop_table("travel_interests")
    op.drop_index(
        "ix_user_profiles_county_code_not_null", table_name="user_profiles"
    )
    op.drop_table("user_profiles")
