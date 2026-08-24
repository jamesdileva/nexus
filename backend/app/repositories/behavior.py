"""Behavior profiles and workflow pattern persistence."""

from __future__ import annotations

from datetime import datetime
from typing import Optional

from sqlmodel import select

from app.db.models import BehaviorProfile, WorkflowPattern
from app.repositories.base import BaseRepository


class BehaviorRepository(BaseRepository):
    """CRUD for behavior profiles and detected workflow patterns."""

    def save_profile(self, profile: BehaviorProfile) -> BehaviorProfile:
        self.session.add(profile)
        self.session.commit()
        self.session.refresh(profile)
        return profile

    def get_latest_profile(self, user_id: str) -> Optional[BehaviorProfile]:
        """Most recent active profile for the user, or None."""
        statement = (
            select(BehaviorProfile)
            .where(BehaviorProfile.user_id == user_id, BehaviorProfile.active == True)  # noqa: E712
            .order_by(BehaviorProfile.generated_at.desc())
        )
        return self.session.exec(statement).first()

    def save_workflow(self, workflow: WorkflowPattern) -> WorkflowPattern:
        self.session.add(workflow)
        self.session.commit()
        self.session.refresh(workflow)
        return workflow

    def get_workflows(self, user_id: str) -> list[WorkflowPattern]:
        """All workflows for the user, highest confidence first."""
        statement = (
            select(WorkflowPattern)
            .where(WorkflowPattern.user_id == user_id)
            .order_by(WorkflowPattern.confidence.desc())
        )
        return list(self.session.exec(statement).all())

    def delete_stale_workflows(self, user_id: str, older_than: datetime) -> None:
        """Remove workflows not seen since `older_than`."""
        stale = self.session.exec(
            select(WorkflowPattern).where(
                WorkflowPattern.user_id == user_id,
                WorkflowPattern.last_seen < older_than,
            )
        ).all()
        for workflow in stale:
            self.session.delete(workflow)
        self.session.commit()
