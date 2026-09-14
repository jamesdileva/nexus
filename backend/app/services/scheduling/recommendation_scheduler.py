"""RecommendationScheduler: daily recommendation generation.

Generation runs only after the configured observation period has
completed (rule 4: observation before recommendation) and is exposed as
an asyncio background loop plus an immediate `run_now()` trigger.

The observation clock is wall-clock time persisted in SQLite
(`users.observation_start`), so the app may be closed during the waiting
period. To avoid requiring 24h of continuous uptime, the background loop
runs a short-delayed catch-up pass on startup and `run_now()` ensures a
behavior profile exists before generating.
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
# Short post-startup delay before the catch-up pass so DB init and the
# collector settle first. Production passes 5s via main.py; tests use 0.
DEFAULT_STARTUP_DELAY_SECONDS = 0.0
SessionFactory = Callable[[], Session]


def _utcnow() -> datetime:
    """Current UTC time as a naive datetime (SQLite-friendly)."""
    return datetime.now(timezone.utc).replace(tzinfo=None)


def _default_session_factory() -> Session:
    """Session bound to the application's singleton engine."""
    from app.db.connection import get_engine

    return Session(get_engine())


def observation_period_complete(user: Optional[User]) -> bool:
    """True once onboarding finished and the observation window elapsed.

    Delegates to the onboarding single source of truth so the gate and the
    status endpoint can never drift apart.
    """
    from app.api.v1.onboarding import is_observation_complete

    return is_observation_complete(user)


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

    async def schedule_daily(
        self, startup_delay_seconds: float = DEFAULT_STARTUP_DELAY_SECONDS
    ) -> None:
        """Catch-up pass shortly after startup, then generate every interval.

        The startup pass is what fixes the "must keep the app open 24h"
        bug: previously the loop slept a full interval before the first
        `run_now()`, so every restart reset the countdown. Deduplication in
        the opportunity engine (existing titles, dismissals included) makes
        repeat catch-up passes safe.
        """
        if startup_delay_seconds > 0:
            await asyncio.sleep(startup_delay_seconds)
        else:
            await asyncio.sleep(0)
        try:
            self.run_now()
        except Exception:
            logger.warning(
                "Scheduled recommendation generation failed", exc_info=True
            )
        while True:
            await asyncio.sleep(self.interval_seconds)
            try:
                self.run_now()
            except Exception:
                logger.warning(
                    "Scheduled recommendation generation failed", exc_info=True
                )

    def _ensure_profile(self, session: Session, user_id: str) -> bool:
        """Build a behavior profile when none exists yet (lazy import).

        Returns True when a profile is available afterwards. Failures are
        swallowed: the caller falls back to the gated empty result.
        """
        try:
            from app.repositories.behavior import BehaviorRepository
            from app.services.analysis.behavior_engine import (
                BehaviorEngineService,
            )

            if BehaviorRepository(session).get_latest_profile(user_id) is None:
                BehaviorEngineService(session).build_profile(user_id)
                return (
                    BehaviorRepository(session).get_latest_profile(user_id)
                    is not None
                )
            return True
        except Exception:
            logger.warning(
                "Profile ensure failed for user %s", user_id, exc_info=True
            )
            return False

    def run_now(self) -> list[Recommendation]:
        """One immediate gated pass for the current (first) user."""
        with self.session_factory() as session:
            user = session.exec(select(User).order_by(User.created_at)).first()
            if user is None or not observation_period_complete(user):
                return []
            try:
                from app.repositories.behavior import BehaviorRepository
                from app.repositories.recommendations import (
                    RecommendationRepository,
                )

                had_profile = (
                    BehaviorRepository(session).get_latest_profile(user.id)
                    is not None
                )
                if not had_profile:
                    # build_profile() triggers generation via its own hook;
                    # return whatever is stored so callers see the new rows
                    # instead of an empty second-pass result (dedupe guard).
                    self._ensure_profile(session, user.id)
                    return RecommendationRepository(session).get_multi(user.id)
                return OpportunityEngineService(session).generate_recommendations(
                    user.id
                )
            except NoBehaviorProfileError:
                # Normal pre-profile state for a scheduled run.
                return []
