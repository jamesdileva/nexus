"""Recommendation listing and status management endpoints."""

from __future__ import annotations

from typing import Annotated, Optional

from fastapi import APIRouter, Depends, HTTPException, Query

from app.api.v1.onboarding import NO_USER_ID, current_user_id
from app.db.connection import get_session
from app.repositories.recommendations import RecommendationRepository
from app.schemas.recommendations import (
    GenerateRecommendationsResponse,
    RecommendationListResponse,
    RecommendationRead,
    StatusUpdateRequest,
    StatusUpdateResponse,
)
from app.services.recommendations.opportunity_engine import (
    NoBehaviorProfileError,
    OpportunityEngineService,
)
from sqlmodel import Session

router = APIRouter(prefix="/recommendations", tags=["recommendations"])

SessionDep = Annotated[Session, Depends(get_session)]
UserIdDep = Annotated[str, Depends(current_user_id)]


@router.get("", response_model=RecommendationListResponse)
def list_recommendations(
    session: SessionDep,
    user_id: UserIdDep,
    status: Annotated[Optional[str], Query()] = None,
    limit: Annotated[int, Query(ge=1, le=100)] = 50,
) -> RecommendationListResponse:
    """Recommendations for the current user, newest first."""
    repository = RecommendationRepository(session)
    recommendations = repository.get_multi(user_id, status=status, limit=limit)
    return RecommendationListResponse(
        recommendations=recommendations,
        total_new=repository.get_new_count(user_id),
    )


@router.post("/generate", response_model=GenerateRecommendationsResponse)
def generate_recommendations(
    session: SessionDep, user_id: UserIdDep
) -> GenerateRecommendationsResponse:
    """Dev/admin trigger: one template-based generation pass.

    Builds the behavior profile on demand when none exists yet, so the
    button works pre-observation instead of 409ing into a dead end.
    """
    if user_id == NO_USER_ID:
        raise HTTPException(
            status_code=409, detail="Complete onboarding first"
        )
    try:
        created = OpportunityEngineService(session).generate_recommendations(user_id)
    except NoBehaviorProfileError:
        from app.services.analysis.behavior_engine import BehaviorEngineService

        BehaviorEngineService(session).build_profile(user_id)
        try:
            created = OpportunityEngineService(session).generate_recommendations(
                user_id
            )
        except NoBehaviorProfileError as exc:
            raise HTTPException(status_code=409, detail=str(exc)) from exc
    return GenerateRecommendationsResponse(generated=len(created), recommendations=created)


@router.get("/{recommendation_id}", response_model=RecommendationRead)
def get_recommendation(
    recommendation_id: str,
    session: SessionDep,
) -> RecommendationRead:
    """Fetch a single recommendation by ID."""
    recommendation = RecommendationRepository(session).get(recommendation_id)
    if recommendation is None:
        raise HTTPException(status_code=404, detail="Recommendation not found")
    return recommendation


@router.put("/{recommendation_id}/status", response_model=StatusUpdateResponse)
def update_recommendation_status(
    recommendation_id: str,
    payload: StatusUpdateRequest,
    session: SessionDep,
) -> StatusUpdateResponse:
    """Transition a recommendation's lifecycle status."""
    updated = RecommendationRepository(session).update_status(
        recommendation_id,
        payload.status,
        dismissed_reason=payload.dismissed_reason,
    )
    if updated is None:
        raise HTTPException(status_code=404, detail="Recommendation not found")
    return updated
