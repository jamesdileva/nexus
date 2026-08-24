"""User feedback processing (Impl Guide Section 4.9).

Records ratings, translates them into recommendation lifecycle status,
and exposes history plus per-recommendation aggregates for the API and
the RelevanceLearner.
"""

from __future__ import annotations

from sqlmodel import Session, select

from app.db.models import Feedback, Recommendation
from app.repositories.feedback import FeedbackCreate, FeedbackRepository
from app.repositories.recommendations import RecommendationRepository
from app.schemas.recommendations import FeedbackEntryRead, FeedbackHistoryResponse

# Lifecycle status implied by each rating; dismissals record why.
STATUS_BY_RATING = {
    "useful": "accepted",
    "not_useful": "dismissed",
    "ignore": "dismissed",
}


class FeedbackService:
    """Processes feedback: records ratings and updates recommendation status."""

    def __init__(self, session: Session) -> None:
        self.session = session

    def process_feedback(self, feedback: FeedbackCreate) -> Feedback:
        """Store a rating and apply its lifecycle transition to the target."""
        recommendations = RecommendationRepository(self.session)
        recommendation = recommendations.get(feedback.recommendation_id)
        if recommendation is None:
            raise ValueError("Recommendation not found")
        record = FeedbackRepository(self.session).create(feedback)
        status = STATUS_BY_RATING.get(record.rating)
        if status is not None:
            reason = f"feedback:{record.rating}" if status == "dismissed" else None
            recommendations.update_status(
                recommendation.id, status, dismissed_reason=reason
            )
        return record

    def get_feedback_history(self, user_id: str) -> FeedbackHistoryResponse:
        """All of the user's ratings, newest first, with recommendation context."""
        statement = (
            select(Feedback, Recommendation)
            .join(Recommendation, Feedback.recommendation_id == Recommendation.id)
            .where(Recommendation.user_id == user_id)
            .order_by(Feedback.created_at.desc())
        )
        entries = [
            FeedbackEntryRead(
                id=feedback.id,
                recommendation_id=feedback.recommendation_id,
                recommendation_title=recommendation.title,
                category=recommendation.category,
                rating=feedback.rating,
                comment=feedback.comment,
                created_at=feedback.created_at,
            )
            for feedback, recommendation in self.session.exec(statement).all()
        ]
        return FeedbackHistoryResponse(entries=entries)

    def get_recommendation_ratings(self, recommendation_id: str) -> dict:
        """Counts per rating value plus the total for one recommendation."""
        return FeedbackRepository(self.session).get_rating_summary(recommendation_id)
