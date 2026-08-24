"""User feedback persistence and rating aggregation."""

from __future__ import annotations

from typing import Optional
from uuid import uuid4

from pydantic import BaseModel
from sqlmodel import select

from app.db.models import Feedback
from app.repositories.base import BaseRepository

_RATINGS = ("useful", "not_useful", "ignore")


class FeedbackCreate(BaseModel):
    """Payload for inserting new feedback."""

    recommendation_id: str
    user_id: str
    rating: str
    comment: Optional[str] = None


class FeedbackRepository(BaseRepository):
    """CRUD + aggregation for feedback entries."""

    def create(self, feedback: FeedbackCreate) -> Feedback:
        model = Feedback(id=str(uuid4()), **feedback.model_dump())
        self.session.add(model)
        self.session.commit()
        self.session.refresh(model)
        return model

    def get_for_recommendation(self, recommendation_id: str) -> list[Feedback]:
        """All feedback recorded for one recommendation."""
        statement = select(Feedback).where(
            Feedback.recommendation_id == recommendation_id
        )
        return list(self.session.exec(statement).all())

    def get_rating_summary(self, recommendation_id: str) -> dict:
        """Counts per rating value plus the total."""
        entries = self.get_for_recommendation(recommendation_id)
        summary: dict = {rating: 0 for rating in _RATINGS}
        for entry in entries:
            summary[entry.rating] = summary.get(entry.rating, 0) + 1
        summary["total"] = len(entries)
        return summary
