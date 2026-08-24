"""Behavior profiles and workflow pattern persistence."""

from __future__ import annotations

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

    def deactivate_profiles(self, user_id: str) -> None:
        """Mark all of the user's active profiles inactive."""
        stale = self.session.exec(
            select(BehaviorProfile).where(
                BehaviorProfile.user_id == user_id,
                BehaviorProfile.active == True,  # noqa: E712
            )
        ).all()
        for profile in stale:
            profile.active = False
            self.session.add(profile)
        if stale:
            self.session.commit()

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

    def upsert_workflow(self, workflow: WorkflowPattern) -> WorkflowPattern:
        """Insert a detected pattern, or refresh stats on the existing row.

        A pattern is identified by (user_id, name); rebuilding the profile
        reuses the original row instead of inserting duplicates.
        """
        existing = self.session.exec(
            select(WorkflowPattern).where(
                WorkflowPattern.user_id == workflow.user_id,
                WorkflowPattern.name == workflow.name,
            )
        ).first()
        if existing is None:
            self.session.add(workflow)
            self.session.commit()
            self.session.refresh(workflow)
            return workflow
        existing.sequence = workflow.sequence
        existing.frequency = workflow.frequency
        existing.consistency = workflow.consistency
        existing.confidence = workflow.confidence
        existing.avg_duration_ms = workflow.avg_duration_ms
        existing.first_seen = min(existing.first_seen, workflow.first_seen)
        existing.last_seen = max(existing.last_seen, workflow.last_seen)
        self.session.add(existing)
        self.session.commit()
        self.session.refresh(existing)
        return existing

    def purge_workflows_not_in(self, user_id: str, names: set[str]) -> None:
        """Delete the user's workflow patterns that were not re-detected."""
        stale = self.session.exec(
            select(WorkflowPattern).where(
                WorkflowPattern.user_id == user_id,
                ~WorkflowPattern.name.in_(names),
            )
        ).all()
        for workflow in stale:
            self.session.delete(workflow)
        self.session.commit()

    def get_workflows(self, user_id: str) -> list[WorkflowPattern]:
        """All workflows for the user, confidence desc, name as tiebreak."""
        statement = (
            select(WorkflowPattern)
            .where(WorkflowPattern.user_id == user_id)
            .order_by(WorkflowPattern.confidence.desc(), WorkflowPattern.name)
        )
        return list(self.session.exec(statement).all())
