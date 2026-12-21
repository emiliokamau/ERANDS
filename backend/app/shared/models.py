"""Central SQLAlchemy model registry for Alembic metadata discovery.

Import this module wherever the full schema metadata is required (for example
in ``database/migrations/env.py``). Feature code should import models only from
its own module.
"""

from app.modules.auth.models import AuthAuditEvent, AuthSession, User, UserIdentity
from app.modules.erands.models import Erand, ErandCategory, ErandMedia, ErandStatusHistory
from app.modules.participants.models import ErandCapacityState, ErandMembership, MembershipEvent
from app.modules.profiles.models import ProfileInterest, TravelInterest, UserProfile
from app.modules.verification.models import (
    IdentityVerificationStatus,
    ProviderWebhookInbox,
    VerificationCase,
    VerificationConsentRecord,
    VerificationEvent,
    VerificationNoticeRecord,
    VerificationReviewAction,
)
from app.shared.database import Base
from app.shared.outbox import OutboxEvent

__all__ = [
    "AuthAuditEvent",
    "AuthSession",
    "Base",
    "Erand",
    "ErandCapacityState",
    "ErandCategory",
    "ErandMedia",
    "ErandMembership",
    "ErandStatusHistory",
    "IdentityVerificationStatus",
    "MembershipEvent",
    "OutboxEvent",
    "ProfileInterest",
    "ProviderWebhookInbox",
    "TravelInterest",
    "User",
    "UserIdentity",
    "UserProfile",
    "VerificationCase",
    "VerificationConsentRecord",
    "VerificationEvent",
    "VerificationNoticeRecord",
    "VerificationReviewAction",
]
