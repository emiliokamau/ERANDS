"""Idempotent seed script for Feature 02 Kenya-relevant travel interests.

Run via:
    python database/seed/seed_travel_interests.py
"""

from pathlib import Path
import sys
import uuid

from sqlalchemy import select
from sqlalchemy.orm import Session

REPO_ROOT = Path(__file__).resolve().parents[2]
BACKEND_DIR = REPO_ROOT / "backend"
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.core.config import get_settings  # noqa: E402
from app.modules.profiles.models import TravelInterest  # noqa: E402
from app.shared.database import build_engine  # noqa: E402

KENYA_INITIAL_INTERESTS: list[tuple[str, str]] = [
    ("hiking", "Hiking"),
    ("museums", "Museums"),
    ("road-trips", "Road Trips"),
    ("nightlife", "Nightlife"),
    ("beach", "Beach"),
    ("camping", "Camping"),
    ("wildlife-safari", "Wildlife & Safari"),
    ("food-culture", "Food & Culture"),
    ("photography", "Photography"),
    ("wellness", "Wellness"),
]

# Deterministic UUIDv5 namespace so seed IDs are reproducible across environments.
_SEED_NAMESPACE = uuid.UUID("6d6c3d2a-8b93-4e85-9e08-7f3a1c2d0b11")


def seed_travel_interests(session: Session) -> int:
    """Insert or update the initial Kenya travel interests idempotently.

    Returns the number of newly inserted rows.
    """
    inserted = 0
    for slug, label in KENYA_INITIAL_INTERESTS:
        existing = session.scalar(
            select(TravelInterest).where(TravelInterest.slug == slug)
        )
        if existing is None:
            session.add(
                TravelInterest(
                    id=uuid.uuid5(_SEED_NAMESPACE, slug),
                    slug=slug,
                    label=label,
                    active=True,
                )
            )
            inserted += 1
        else:
            existing.label = label
            existing.active = True
    session.commit()
    return inserted


def main() -> None:
    settings = get_settings()
    engine = build_engine(settings.DATABASE_DIRECT_URL)
    with Session(engine) as session:
        count = seed_travel_interests(session)
    print(f"Seeded travel_interests idempotently ({count} new rows).")


if __name__ == "__main__":
    main()
