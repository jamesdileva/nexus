"""User feedback submission and history endpoints."""

from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException
from sqlmodel import Session

from app.api.v1.onboarding import current_user_id
from app.db.connection import get_session
from app.repositories.feedback import FeedbackCreate
from app.schemas.recommendations import (
    FeedbackCreatedResponse,
    FeedbackHistoryResponse,
    FeedbackRequest,
)
from app.services.feedback_service import FeedbackService

router = APIRouter(prefix="/feedback", tags=["feedback"])

SessionDep = Annotated[Session, Depends(get_session)]
UserIdDep = Annotated[str, Depends(current_user_id)]


@router.post("/", response_model=FeedbackCreatedResponse)
def submit_feedback(
    payload: FeedbackRequest,
    session: SessionDep,
    user_id: UserIdDep,
) -> FeedbackCreatedResponse:
    """Record a rating; the rating also updates the recommendation status."""
    try:
        feedback = FeedbackService(session).process_feedback(
            FeedbackCreate(
                recommendation_id=payload.recommendation_id,
                user_id=user_id,
                rating=payload.rating,
                comment=payload.comment,
            )
        )
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    return FeedbackCreatedResponse(
        id=feedback.id,
        recommendation_id=feedback.recommendation_id,
        rating=feedback.rating,
    )


@router.get("/history", response_model=FeedbackHistoryResponse)
def feedback_history(session: SessionDep, user_id: UserIdDep) -> FeedbackHistoryResponse:
    """All ratings recorded by the current user, newest first."""
    return FeedbackService(session).get_feedback_history(user_id)
