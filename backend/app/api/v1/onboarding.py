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


def observation_days_remaining(user: Optional[User]) -> int:
    """Days left in the observation window (configured period until it starts)."""
    total = (
        user.observation_days
        if user is not None and user.observation_days
        else DEFAULT_OBSERVATION_DAYS
    )
    if user is None or user.observation_start is None:
        return total
    elapsed_days = (_utcnow() - user.observation_start).days
    return max(0, total - elapsed_days)


class OnboardingStatusResponse(BaseModel):
    """Onboarding progress snapshot."""

    onboarding_complete: bool
    observation_days_remaining: int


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
    """Check whether onboarding is complete and how many days remain."""
    user = find_default_user(session)
    return OnboardingStatusResponse(
        onboarding_complete=user.onboarding_complete if user else False,
        observation_days_remaining=observation_days_remaining(user),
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
