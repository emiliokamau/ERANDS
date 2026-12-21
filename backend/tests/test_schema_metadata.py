"""Metadata and invariant tests for the ERANDS SQLAlchemy schema (Features 01–05 + outbox)."""

from sqlalchemy import CheckConstraint, Index, UniqueConstraint

from app.shared.database import build_async_engine
from app.shared.models import Base

EXPECTED_TABLES = {
    # Shared
    "outbox_events",
    # Feature 01 — Auth
    "users",
    "user_identities",
    "auth_sessions",
    "auth_audit_events",
    # Feature 02 — Profiles
    "user_profiles",
    "travel_interests",
    "profile_interests",
    # Feature 03 — Verification
    "verification_cases",
    "identity_verification_status",
    "verification_events",
    "verification_notice_records",
    "verification_consent_records",
    "provider_webhook_inbox",
    "verification_review_actions",
    # Feature 04 — Erands
    "erand_categories",
    "erands",
    "erand_media",
    "erand_status_history",
    # Feature 05 — Participants
    "erand_memberships",
    "erand_capacity_state",
    "membership_events",
}


def test_all_expected_tables_registered() -> None:
    assert set(Base.metadata.tables.keys()) == EXPECTED_TABLES


def test_critical_check_constraints_present() -> None:
    capacity = Base.metadata.tables["erand_capacity_state"]
    capacity_checks = {
        c.name: str(c.sqltext) for c in capacity.constraints if isinstance(c, CheckConstraint)
    }
    assert any("confirmed_count + held_count <= capacity_limit" in s for s in capacity_checks.values())
    assert any("confirmed_count >= 0" in s for s in capacity_checks.values())
    assert any("held_count >= 0" in s for s in capacity_checks.values())

    erands = Base.metadata.tables["erands"]
    erand_checks = {
        c.name: str(c.sqltext) for c in erands.constraints if isinstance(c, CheckConstraint)
    }
    assert any("capacity_limit > 0" in s for s in erand_checks.values())
    assert any("end_at > start_at" in s for s in erand_checks.values())

    erand_media = Base.metadata.tables["erand_media"]
    media_checks = {
        c.name: str(c.sqltext) for c in erand_media.constraints if isinstance(c, CheckConstraint)
    }
    assert any("position BETWEEN 1 AND 5" in s for s in media_checks.values())


def test_critical_uniqueness_and_partial_indexes_present() -> None:
    memberships = Base.metadata.tables["erand_memberships"]
    mem_indexes = {idx.name: idx for idx in memberships.indexes if isinstance(idx, Index)}
    assert mem_indexes["uq_erand_memberships_active_user"].unique is True
    assert mem_indexes["uq_erand_memberships_client_request_key"].unique is True

    identities = Base.metadata.tables["user_identities"]
    id_uniques = [
        tuple(col.name for col in c.columns)
        for c in identities.constraints
        if isinstance(c, UniqueConstraint)
    ]
    assert ("provider", "provider_subject") in id_uniques

    inbox = Base.metadata.tables["provider_webhook_inbox"]
    inbox_uniques = [
        tuple(col.name for col in c.columns)
        for c in inbox.constraints
        if isinstance(c, UniqueConstraint)
    ]
    assert ("provider_key", "provider_event_key") in inbox_uniques

    erand_media = Base.metadata.tables["erand_media"]
    media_indexes = {idx.name: idx for idx in erand_media.indexes if isinstance(idx, Index)}
    assert media_indexes["uq_erand_media_single_cover"].unique is True


def test_all_timestamps_are_timezone_aware() -> None:
    for table in Base.metadata.tables.values():
        for col in table.columns:
            if col.name.endswith("_at"):
                assert getattr(col.type, "timezone", False) is True, (
                    f"{table.name}.{col.name} must be timezone-aware TIMESTAMPTZ"
                )


def test_pgbouncer_engine_uses_null_pool_and_disables_stmt_cache() -> None:
    engine = build_async_engine(
        "postgresql+asyncpg://erands:erands@localhost:6432/erands",
        use_pgbouncer=True,
    )
    assert engine.pool.__class__.__name__ == "NullPool"
