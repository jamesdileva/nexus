"""Insight persistence: storage and retrieval of generated insights."""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Optional
from uuid import uuid4

from pydantic import BaseModel
from sqlmodel import select

from app.db.models import Insight
from app.repositories.base import BaseRepository


def _utcnow() -> datetime:
    return datetime.now(timezone.utc).replace(tzinfo=None)


class InsightCreate(BaseModel):
    """Payload for inserting a new insight."""

    user_id: str
    title: str
    description: str
    category: str
    evidence_ref: list = []
    confidence: float = 0.0
    predictive: bool = False
    created_at: Optional[datetime] = None


class InsightRepository(BaseRepository):
    """CRUD for AI-generated insights."""

    def create(self, insight: InsightCreate) -> Insight:
        payload = insight.model_dump()
        if payload["created_at"] is None:
            payload["created_at"] = _utcnow()
        model = Insight(id=str(uuid4()), **payload)
        self.session.add(model)
        self.session.commit()
        self.session.refresh(model)
        return model

    def get_multi(
        self, user_id: str, limit: int = 50, predictive: Optional[bool] = None
    ) -> list[Insight]:
        """Insights for a user, newest first; optionally filter by kind."""
        statement = select(Insight).where(Insight.user_id == user_id)
        if predictive is not None:
            statement = statement.where(Insight.predictive == predictive)
        rows = self.session.exec(
            statement.order_by(Insight.created_at.desc()).limit(limit)
        )
        return list(rows.all())

    def existing_titles(self, user_id: str) -> set[str]:
        """Titles already stored for the user (dedup for generation passes)."""
        rows = self.session.exec(
            select(Insight.title).where(Insight.user_id == user_id)
        ).all()
        return set(rows)
