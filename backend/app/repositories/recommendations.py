"""Recommendation persistence and status management."""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Optional
from uuid import uuid4

from pydantic import BaseModel
from sqlmodel import func, select

from app.db.models import Recommendation
from app.repositories.base import BaseRepository


def _utcnow() -> datetime:
    return datetime.now(timezone.utc).replace(tzinfo=None)


class RecommendationCreate(BaseModel):
    """Payload for inserting a new recommendation."""

    user_id: str
    title: str
    description: str
    category: str
    evidence: list
    confidence: float
    potential_benefit: str


class RecommendationRepository(BaseRepository):
    """CRUD + status workflow for recommendations."""

    def create(self, rec: RecommendationCreate) -> Recommendation:
        model = Recommendation(
            id=str(uuid4()),
            **rec.model_dump(),
        )
        self.session.add(model)
        self.session.commit()
        self.session.refresh(model)
        return model

    def get_multi(
        self, user_id: str, status: Optional[str] = None, limit: int = 50
    ) -> list[Recommendation]:
        """Recommendations for a user, newest first, optionally filtered by status."""
        statement = select(Recommendation).where(Recommendation.user_id == user_id)
        if status is not None:
            statement = statement.where(Recommendation.status == status)
        statement = statement.order_by(Recommendation.created_at.desc()).limit(limit)
        return list(self.session.exec(statement).all())

    def get(self, id: str) -> Optional[Recommendation]:
        """Fetch a single recommendation by ID."""
        return self.session.get(Recommendation, id)

    def update_status(
        self,
        id: str,
        status: str,
        dismissed_reason: Optional[str] = None,
    ) -> Optional[Recommendation]:
        """Transition a recommendation's status; stamps the update time."""
        rec = self.session.get(Recommendation, id)
        if rec is None:
            return None
        rec.status = status
        if dismissed_reason is not None:
            rec.dismissed_reason = dismissed_reason
        rec.updated_at = _utcnow()
        self.session.add(rec)
        self.session.commit()
        self.session.refresh(rec)
        return rec

    def get_by_title(self, user_id: str, title: str) -> list[Recommendation]:
        """All stored recommendations sharing a title, any status."""
        statement = (
            select(Recommendation)
            .where(Recommendation.user_id == user_id, Recommendation.title == title)
            .order_by(Recommendation.created_at.desc())
        )
        return list(self.session.exec(statement).all())

    def existing_titles(self, user_id: str) -> set[str]:
        """Titles of every recommendation already stored for the user."""
        statement = select(Recommendation).where(Recommendation.user_id == user_id)
        return {rec.title for rec in self.session.exec(statement).all()}

    def get_new_count(self, user_id: str) -> int:
        """Number of recommendations still marked "new"."""
        statement = (
            select(func.count())
            .select_from(Recommendation)
            .where(Recommendation.user_id == user_id, Recommendation.status == "new")
        )
        return int(self.session.exec(statement).one())
