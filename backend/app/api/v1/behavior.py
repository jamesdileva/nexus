"""Behavior profile, workflow, and friction endpoints."""

from __future__ import annotations

from fastapi import APIRouter, Depends

from app.api.v1.onboarding import NO_USER_ID, current_user_id
from app.db.connection import get_session
from app.repositories.behavior import BehaviorRepository
from app.schemas.behavior import (
    FrictionPointsResponse,
    ProfileResponse,
    WorkflowsResponse,
)
from typing import Annotated

from sqlmodel import Session

router = APIRouter(prefix="/profile", tags=["profile"])

SessionDep = Annotated[Session, Depends(get_session)]
UserIdDep = Annotated[str, Depends(current_user_id)]


@router.get("", response_model=ProfileResponse)
def get_profile(
    session: SessionDep,
    user_id: UserIdDep,
) -> ProfileResponse:
    """Latest behavior profile; an empty structure before first generation."""
    profile = BehaviorRepository(session).get_latest_profile(user_id)
    if profile is None:
        return ProfileResponse(
            interests=[],
            workflows=[],
            pain_points=[],
            friction_score=0.0,
        )
    data = profile.profile_data if isinstance(profile.profile_data, dict) else {}
    return ProfileResponse(
        interests=profile.interests or [],
        interest_confidence=data.get("interest_confidence") or {},
        workflows=profile.workflows or [],
        pain_points=profile.pain_points or [],
        friction_score=profile.friction_score,
        generated_at=profile.generated_at,
    )


@router.get("/workflows", response_model=WorkflowsResponse)
def get_workflows(
    session: SessionDep,
    user_id: UserIdDep,
) -> WorkflowsResponse:
    """Detected workflow patterns, highest confidence first."""
    workflows = (
        []
        if user_id == NO_USER_ID
        else BehaviorRepository(session).get_workflows(user_id)
    )
    return WorkflowsResponse(workflows=workflows)


@router.get("/friction", response_model=FrictionPointsResponse)
def get_friction_points(
    session: SessionDep,
    user_id: UserIdDep,
) -> FrictionPointsResponse:
    """Friction signals from the latest profile."""
    profile = BehaviorRepository(session).get_latest_profile(user_id)
    return FrictionPointsResponse(
        friction_points=(profile.pain_points or []) if profile else []
    )
