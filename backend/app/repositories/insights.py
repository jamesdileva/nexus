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

    def get_multi(self, user_id: str, limit: int = 50) -> list[Insight]:
        """Insights for a user, newest first."""
        statement = (
            select(Insight)
            .where(Insight.user_id == user_id)
            .order_by(Insight.created_at.desc())
            .limit(limit)
        )
        return list(self.session.exec(statement).all())
