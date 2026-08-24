"""BehaviorEngineService: builds the user's digital behavior profile."""

from __future__ import annotations

import json
from datetime import datetime, timedelta, timezone
from functools import lru_cache
from pathlib import Path
from typing import Optional
from uuid import uuid4

from sqlmodel import Session

from app.db.models import ActivityEvent, BehaviorProfile, User, WorkflowPattern
from app.repositories.activity import ActivityRepository
from app.repositories.behavior import BehaviorRepository
from app.services.analysis.friction_detector import FrictionDetector
from app.services.analysis.pattern_detector import PatternDetector

OBSERVATION_WINDOW_DAYS = 30
CATEGORIES_PATH = Path(__file__).resolve().parents[2] / "data" / "app_categories.json"

# Severity weights used to aggregate friction signals into one score.
FRICTION_WEIGHTS = {"low": 0.05, "medium": 0.15, "high": 0.35}


def _utcnow() -> datetime:
    """Current UTC time as a naive datetime."""
    return datetime.now(timezone.utc).replace(tzinfo=None)


@lru_cache(maxsize=1)
def load_categories() -> dict[str, dict[str, str]]:
    """Category mappings from backend/app/data/app_categories.json."""
    with CATEGORIES_PATH.open(encoding="utf-8") as handle:
        return json.load(handle)


def categorize_event(event: ActivityEvent) -> str:
    """Map an event's domain (preferred) or process name to a category."""
    categories = load_categories()
    domain = (event.domain or "").lower()
    if domain:
        matched = categories["domains"].get(domain)
        if matched:
            return matched
    name = (
        (event.application or "").replace("\\", "/").rsplit("/", 1)[-1].lower()
    )
    return categories["applications"].get(name, "Other")


class BehaviorEngineService:
    """Builds and persists a behavior profile from observed activity evidence."""

    def __init__(self, session: Session) -> None:
        self.session = session
        self.activity_repository = ActivityRepository(session)
        self.behavior_repository = BehaviorRepository(session)
        self.pattern_detector = PatternDetector()
        self.friction_detector = FrictionDetector()

    def build_profile(
        self, user_id: str, now: Optional[datetime] = None
    ) -> BehaviorProfile:
        """Build or rebuild the user's behavior profile and save it."""
        moment = now or _utcnow()
        events = self._events_for_user(user_id, moment)
        interests = self._detect_interests(events)
        workflows = self._detect_workflows(user_id, events)
        pain_points = self._detect_friction(events, now=moment)
        friction_score = self._calculate_friction_score(pain_points)
        profile = BehaviorProfile(
            id=str(uuid4()),
            user_id=user_id,
            interests=interests,
            workflows=[workflow.id for workflow in workflows],
            pain_points=pain_points,
            friction_score=friction_score,
            profile_data={"event_count": len(events)},
        )
        return self.behavior_repository.save_profile(profile)

    def _events_for_user(self, user_id: str, now: datetime) -> list[ActivityEvent]:
        """Events across the observation window ending at `now`."""
        user = self.session.get(User, user_id)
        if user is not None and user.observation_start is not None:
            start = user.observation_start
        else:
            start = now - timedelta(days=OBSERVATION_WINDOW_DAYS)
        return self.activity_repository.get_events_for_analysis(
            user_id, start=start, end=now
        )

    def _detect_interests(self, events: list[ActivityEvent]) -> list[str]:
        """Rank interest categories by total tracked engagement time."""
        totals: dict[str, int] = {}
        for event in events:
            category = categorize_event(event)
            if category == "Other":
                continue
            totals[category] = totals.get(category, 0) + (event.duration_ms or 0)
        ranked = sorted(totals.items(), key=lambda item: (-item[1], item[0]))
        return [category for category, _total in ranked]

    def _detect_workflows(
        self, user_id: str, events: list[ActivityEvent]
    ) -> list[WorkflowPattern]:
        """Detect repeated app sequences and persist each pattern.

        Rebuilds upsert by (user_id, name) and purge patterns that no
        longer appear in the current observation window.
        """
        detected = self.pattern_detector.detect_workflows(events, user_id=user_id)
        saved = [self.behavior_repository.upsert_workflow(pattern) for pattern in detected]
        self.behavior_repository.purge_workflows_not_in(
            user_id, {workflow.name for workflow in saved}
        )
        return saved

    def _detect_friction(
        self, events: list[ActivityEvent], now: Optional[datetime] = None
    ) -> list[dict]:
        """Friction signals detected in the given events."""
        return self.friction_detector.detect(events, now=now)

    @staticmethod
    def _calculate_friction_score(pain_points: list[dict]) -> float:
        """Weighted sum of signal severities, capped to the 0.0-1.0 range."""
        score = sum(
            FRICTION_WEIGHTS.get(point.get("severity"), 0.0)
            for point in pain_points
        )
        return round(min(score, 1.0), 2)
