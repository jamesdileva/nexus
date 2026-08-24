"""User feedback submission endpoint."""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException
from sqlmodel import Session

from app.api.v1.onboarding import current_user_id
from app.db.connection import get_session
from app.repositories.feedback import FeedbackCreate, FeedbackRepository
from app.repositories.recommendations import RecommendationRepository
from app.schemas.recommendations import FeedbackCreatedResponse, FeedbackRequest
from typing import Annotated

router = APIRouter(prefix="/feedback", tags=["feedback"])

SessionDep = Annotated[Session, Depends(get_session)]
UserIdDep = Annotated[str, Depends(current_user_id)]


@router.post("/", response_model=FeedbackCreatedResponse)
def submit_feedback(
    payload: FeedbackRequest,
    session: SessionDep,
    user_id: UserIdDep,
) -> FeedbackCreatedResponse:
    """Record a rating for an existing recommendation."""
    recommendation = RecommendationRepository(session).get(payload.recommendation_id)
    if recommendation is None:
        raise HTTPException(status_code=404, detail="Recommendation not found")
    feedback = FeedbackRepository(session).create(
        FeedbackCreate(
            recommendation_id=payload.recommendation_id,
            user_id=user_id,
            rating=payload.rating,
            comment=payload.comment,
        )
    )
    return FeedbackCreatedResponse(
        id=feedback.id,
        recommendation_id=feedback.recommendation_id,
        rating=feedback.rating,
    )
