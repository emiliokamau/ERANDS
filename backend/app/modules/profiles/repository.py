"""SQLAlchemy repository for Feature 02 tables only."""

from datetime import UTC, datetime
from typing import Any
from uuid import UUID, uuid4

from sqlalchemy import delete, select, update
from sqlalchemy.orm import Session

from app.modules.profiles.models import ProfileInterest, TravelInterest, UserProfile


class OptimisticConcurrencyError(Exception):
    """Raised when an update's expected version does not match the stored row."""


class ProfileRepository:
    """Data-access layer strictly scoped to Feature 02 tables."""

    def get_by_user_id(self, db: Session, user_id: UUID) -> UserProfile | None:
        return db.scalar(select(UserProfile).where(UserProfile.user_id == user_id))

    def get_visibility_by_user_id(
        self, db: Session, user_id: UUID
    ) -> tuple[UUID, str] | None:
        row = db.execute(
            select(UserProfile.user_id, UserProfile.profile_visibility).where(
                UserProfile.user_id == user_id
            )
        ).first()
        if row is None:
            return None
        return (row[0], row[1])

    def create_profile(
        self,
        db: Session,
        *,
        user_id: UUID,
        display_name: str,
        bio: str | None,
        county_code: str | None,
        locality: str | None,
        profile_visibility: str,
        show_age: bool,
        show_location: bool,
    ) -> UserProfile:
        now = datetime.now(UTC)
        profile = UserProfile(
            id=uuid4(),
            user_id=user_id,
            display_name=display_name,
            bio=bio,
            county_code=county_code,
            locality=locality,
            profile_visibility=profile_visibility,
            show_age=show_age,
            show_location=show_location,
            created_at=now,
            updated_at=now,
            version=1,
        )
        db.add(profile)
        return profile

    def update_profile_with_version(
        self,
        db: Session,
        *,
        profile_id: UUID,
        expected_version: int,
        updates: dict[str, Any],
    ) -> UserProfile:
        values = {
            **updates,
            "updated_at": datetime.now(UTC),
            "version": expected_version + 1,
        }
        stmt = (
            update(UserProfile)
            .where(
                UserProfile.id == profile_id,
                UserProfile.version == expected_version,
            )
            .values(**values)
        )
        result = db.execute(stmt)
        if result.rowcount != 1:
            raise OptimisticConcurrencyError(
                "Profile was modified concurrently; please refresh and retry."
            )
        db.expire_all()
        updated = db.scalar(select(UserProfile).where(UserProfile.id == profile_id))
        assert updated is not None
        return updated

    def list_active_interests(self, db: Session) -> list[TravelInterest]:
        return list(
            db.scalars(
                select(TravelInterest)
                .where(TravelInterest.active.is_(True))
                .order_by(TravelInterest.label.asc())
            ).all()
        )

    def get_active_interests_by_ids(
        self, db: Session, interest_ids: list[UUID]
    ) -> list[TravelInterest]:
        if not interest_ids:
            return []
        return list(
            db.scalars(
                select(TravelInterest).where(
                    TravelInterest.id.in_(interest_ids),
                    TravelInterest.active.is_(True),
                )
            ).all()
        )

    def replace_profile_interests(
        self, db: Session, *, profile_id: UUID, interest_ids: list[UUID]
    ) -> None:
        db.execute(
            delete(ProfileInterest).where(ProfileInterest.profile_id == profile_id)
        )
        for interest_id in interest_ids:
            db.add(ProfileInterest(profile_id=profile_id, interest_id=interest_id))

    def detach_avatar(self, db: Session, *, profile: UserProfile) -> UserProfile:
        return self.update_profile_with_version(
            db,
            profile_id=profile.id,
            expected_version=profile.version,
            updates={"avatar_media_id": None},
        )
