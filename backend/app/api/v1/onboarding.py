"""User & onboarding endpoints; owns default-user resolution.

Single-user system: the first row in `users` is the current user. Read-only
endpoints fall back to a sentinel user id so queries return empty results
gracefully before onboarding has run.
"""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Annotated, Optional
from uuid import uuid4

from fastapi import APIRouter, Depends
from pydantic import BaseModel
from sqlmodel import Session, select

from app.db.connection import get_session
from app.db.models import User

DEFAULT_OBSERVATION_DAYS = 14
NO_USER_ID = "__no_user__"


def _utcnow() -> datetime:
    return datetime.now(timezone.utc).replace(tzinfo=None)


def find_default_user(session: Session) -> Optional[User]:
    """The first user row, or None when onboarding never ran."""
    return session.exec(select(User).order_by(User.created_at)).first()


def ensure_default_user(session: Session) -> User:
    """Return the default user, creating it if this is a fresh install."""
    user = find_default_user(session)
    if user is None:
        user = User(id=str(uuid4()), name="Local User")
        session.add(user)
        session.commit()
        session.refresh(user)
    return user


def current_user_id(session: Annotated[Session, Depends(get_session)]) -> str:
    """Dependency: default user id, or a sentinel that matches no rows."""
    user = find_default_user(session)
    return user.id if user is not None else NO_USER_ID


def observation_elapsed_days(user: Optional[User]) -> int:
    """Full 24h periods elapsed since observation_start (wall-clock)."""
    if user is None or user.observation_start is None:
        return 0
    return max(0, (_utcnow() - user.observation_start).days)


def is_observation_complete(user: Optional[User]) -> bool:
    """True once onboarding finished and the wall-clock window elapsed.

    The clock runs while the app is closed (observation_start is persisted
    in SQLite); no continuous uptime is required.
    """
    if user is None or not user.onboarding_complete:
        return False
    if user.observation_start is None:
        return False
    total = (
        user.observation_days
        if user.observation_days
        else DEFAULT_OBSERVATION_DAYS
    )
    return observation_elapsed_days(user) >= total


def observation_days_remaining(user: Optional[User]) -> int:
    """Days left in the observation window (configured period until it starts)."""
    total = (
        user.observation_days
        if user is not None and user.observation_days
        else DEFAULT_OBSERVATION_DAYS
    )
    if user is None or user.observation_start is None:
        return total
    return max(0, total - observation_elapsed_days(user))


def observation_stats(user: Optional[User], session: Session) -> dict[str, int]:
    """Event volume backing the status payload (never raises)."""
    if user is None:
        return {"event_count": 0, "distinct_active_days": 0}
    try:
        from app.repositories.activity import ActivityRepository

        repository = ActivityRepository(session)
        return {
            "event_count": repository.get_count(user.id),
            "distinct_active_days": repository.get_distinct_active_days(
                user.id, start=user.observation_start
            ),
        }
    except Exception:
        return {"event_count": 0, "distinct_active_days": 0}


class OnboardingStatusResponse(BaseModel):
    """Onboarding progress snapshot."""

    onboarding_complete: bool
    observation_days_remaining: int
    observation_start: Optional[datetime] = None
    observation_days: int = DEFAULT_OBSERVATION_DAYS
    observation_elapsed_days: int = 0
    observation_complete: bool = False
    event_count: int = 0
    distinct_active_days: int = 0


class OnboardingCompleteResponse(BaseModel):
    """Result of completing onboarding."""

    onboarding_complete: bool


class OnboardingRestartResponse(BaseModel):
    """Result of restarting the observation period."""

    onboarding_complete: bool


router = APIRouter(prefix="/onboarding", tags=["onboarding"])


@router.get("/status", response_model=OnboardingStatusResponse)
def onboarding_status(
    session: Annotated[Session, Depends(get_session)],
) -> OnboardingStatusResponse:
    """Check whether onboarding is complete and how many days remain.

    Descriptive insight endpoints (profile/workflows/friction/insights) are
    intentionally NOT gated on this status — only prescriptive recommendation
    generation waits for the observation window.
    """
    user = find_default_user(session)
    stats = observation_stats(user, session)
    return OnboardingStatusResponse(
        onboarding_complete=user.onboarding_complete if user else False,
        observation_days_remaining=observation_days_remaining(user),
        observation_start=user.observation_start if user else None,
        observation_days=(
            user.observation_days
            if user is not None and user.observation_days
            else DEFAULT_OBSERVATION_DAYS
        ),
        observation_elapsed_days=observation_elapsed_days(user),
        observation_complete=is_observation_complete(user),
        event_count=stats["event_count"],
        distinct_active_days=stats["distinct_active_days"],
    )


@router.post("/complete", response_model=OnboardingCompleteResponse)
def complete_onboarding(
    session: Annotated[Session, Depends(get_session)],
) -> OnboardingCompleteResponse:
    """Mark onboarding complete and start the observation clock."""
    user = ensure_default_user(session)
    if not user.onboarding_complete:
        user.onboarding_complete = True
    if user.observation_start is None:
        user.observation_start = _utcnow()
    user.updated_at = _utcnow()
    session.add(user)
    session.commit()
    return OnboardingCompleteResponse(onboarding_complete=True)


@router.post("/restart", response_model=OnboardingRestartResponse)
def restart_onboarding(
    session: Annotated[Session, Depends(get_session)],
) -> OnboardingRestartResponse:
    """Reset onboarding state so setup runs again; collected data is kept."""
    user = ensure_default_user(session)
    user.onboarding_complete = False
    user.observation_start = None
    user.updated_at = _utcnow()
    session.add(user)
    session.commit()
    return OnboardingRestartResponse(onboarding_complete=False)
