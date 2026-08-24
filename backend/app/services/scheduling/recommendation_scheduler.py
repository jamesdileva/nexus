"""RecommendationScheduler: daily recommendation generation.

Generation runs only after the configured observation period has
completed (rule 4: observation before recommendation) and is exposed as
an asyncio background loop plus an immediate `run_now()` trigger.
"""

from __future__ import annotations

import asyncio
import logging
from datetime import datetime, timezone
from typing import Callable, Optional

from sqlmodel import Session, select

from app.db.models import Recommendation, User
from app.services.recommendations.opportunity_engine import (
    NoBehaviorProfileError,
    OpportunityEngineService,
)

logger = logging.getLogger(__name__)

DEFAULT_INTERVAL_HOURS = 24.0
DEFAULT_OBSERVATION_DAYS = 14
SessionFactory = Callable[[], Session]


def _utcnow() -> datetime:
    """Current UTC time as a naive datetime (SQLite-friendly)."""
    return datetime.now(timezone.utc).replace(tzinfo=None)


def _default_session_factory() -> Session:
    """Session bound to the application's singleton engine."""
    from app.db.connection import get_engine

    return Session(get_engine())


def observation_period_complete(user: Optional[User]) -> bool:
    """True once onboarding finished and the observation window elapsed."""
    if user is None or not user.onboarding_complete:
        return False
    if user.observation_start is None:
        return False
    days = user.observation_days or DEFAULT_OBSERVATION_DAYS
    elapsed = (_utcnow() - user.observation_start).days
    return elapsed >= days


def maybe_generate_recommendations(
    session: Session, user_id: str
) -> list[Recommendation]:
    """Post-profile-build trigger; no-op until observation completes.

    Never raises: recommendation generation is a best-effort side effect
    of building a profile and must not break the profile itself.
    """
    try:
        user = session.get(User, user_id)
        if not observation_period_complete(user):
            return []
        return OpportunityEngineService(session).generate_recommendations(user_id)
    except Exception:
        logger.warning(
            "Recommendation generation failed for user %s", user_id, exc_info=True
        )
        return []


class RecommendationScheduler:
    """Runs recommendation generation for the default user every interval."""

    def __init__(
        self,
        session_factory: Optional[SessionFactory] = None,
        interval_hours: float = DEFAULT_INTERVAL_HOURS,
    ) -> None:
        self.session_factory = session_factory or _default_session_factory
        self.interval_seconds = max(float(interval_hours), 0.0) * 3600.0

    async def schedule_daily(self) -> None:
        """Wait one interval, generate, repeat — until cancelled."""
        while True:
            await asyncio.sleep(self.interval_seconds)
            try:
                self.run_now()
            except Exception:
                logger.warning(
                    "Scheduled recommendation generation failed", exc_info=True
                )

    def run_now(self) -> list[Recommendation]:
        """One immediate gated pass for the current (first) user."""
        with self.session_factory() as session:
            user = session.exec(select(User).order_by(User.created_at)).first()
            if user is None or not observation_period_complete(user):
                return []
            try:
                return OpportunityEngineService(session).generate_recommendations(
                    user.id
                )
            except NoBehaviorProfileError:
                # Normal pre-profile state for a scheduled run.
                return []
