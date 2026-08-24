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
from app.services.scheduling.recommendation_scheduler import (
    maybe_generate_recommendations,
)

OBSERVATION_WINDOW_DAYS = 30
CATEGORIES_PATH = Path(__file__).resolve().parents[2] / "data" / "app_categories.json"
DOMAIN_CATEGORIES_PATH = (
    Path(__file__).resolve().parents[2] / "data" / "domain_categories.json"
)


def _utcnow() -> datetime:
    """Current UTC time as a naive datetime."""
    return datetime.now(timezone.utc).replace(tzinfo=None)


@lru_cache(maxsize=1)
def load_categories() -> dict[str, dict[str, str]]:
    """Category mappings from backend/app/data/app_categories.json."""
    with CATEGORIES_PATH.open(encoding="utf-8") as handle:
        return json.load(handle)


@lru_cache(maxsize=1)
def load_domain_categories() -> dict[str, str]:
    """Domain -> interest-category mapping from domain_categories.json."""
    with DOMAIN_CATEGORIES_PATH.open(encoding="utf-8") as handle:
        return json.load(handle)["domains"]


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


def categorize_domain(domain: Optional[str]) -> str:
    """Map a website domain to its interest category ("Other" if unknown)."""
    return load_domain_categories().get((domain or "").lower(), "Other")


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
        browser_visits = self._browser_visits_for_user(user_id, moment)
        totals, active_days = self._interest_evidence(events, browser_visits)
        interests = self._rank_categories(totals)
        interest_confidence = self._interest_confidence(totals, active_days)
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
            profile_data={
                "event_count": len(events),
                "browser_visit_count": len(browser_visits),
                "interest_confidence": interest_confidence,
            },
        )
        # A rebuild supersedes prior snapshots: exactly one active profile
        # per user, so stale rows are never mistaken for current evidence.
        self.behavior_repository.deactivate_profiles(user_id)
        saved = self.behavior_repository.save_profile(profile)
        # Sprint 23: profile build completion triggers recommendation
        # generation (gated on the observation period; never raises).
        maybe_generate_recommendations(self.session, user_id)
        return saved

    def _observation_window(
        self, user_id: str, now: datetime
    ) -> tuple[datetime, datetime]:
        """Observation window [start, now] shared by all evidence queries."""
        user = self.session.get(User, user_id)
        if user is not None and user.observation_start is not None:
            return user.observation_start, now
        return now - timedelta(days=OBSERVATION_WINDOW_DAYS), now

    def _events_for_user(self, user_id: str, now: datetime) -> list[ActivityEvent]:
        """Events across the observation window ending at `now`."""
        start, end = self._observation_window(user_id, now)
        return self.activity_repository.get_events_for_analysis(
            user_id, start=start, end=end
        )

    def _browser_visits_for_user(self, user_id: str, now: datetime) -> list[dict]:
        """Linked browser visits across the same observation window."""
        start, end = self._observation_window(user_id, now)
        return self.activity_repository.get_browser_visits_for_analysis(
            user_id, start=start, end=end
        )

    @staticmethod
    def _interest_evidence(
        events: list[ActivityEvent], browser_visits: list[dict]
    ) -> tuple[dict[str, int], dict[str, set]]:
        """Per-category engagement totals (ms) and observed calendar days."""
        totals: dict[str, int] = {}
        active_days: dict[str, set] = {}

        def record(category: str, duration_ms: int, day) -> None:
            if category == "Other":
                return
            totals[category] = totals.get(category, 0) + duration_ms
            active_days.setdefault(category, set()).add(day)

        for event in events:
            record(
                categorize_event(event),
                event.duration_ms or 0,
                event.timestamp.date(),
            )
        for visit in browser_visits:
            record(
                categorize_domain(visit["domain"]),
                visit["visit_duration_ms"],
                visit["timestamp"].date(),
            )
        return totals, active_days

    def _detect_interests(
        self,
        events: list[ActivityEvent],
        browser_visits: Optional[list[dict]] = None,
    ) -> list[str]:
        """Rank interest categories by engagement time (app + browser evidence).

        Browser visits contribute their visit duration so that long, focused
        site usage outweighs many brief passes.
        """
        totals, _active_days = self._interest_evidence(events, browser_visits or [])
        return self._rank_categories(totals)

    @staticmethod
    def _rank_categories(totals: dict[str, int]) -> list[str]:
        """Categories by descending engagement time, name as tiebreaker."""
        ranked = sorted(totals.items(), key=lambda item: (-item[1], item[0]))
        return [category for category, _total in ranked]

    @staticmethod
    def _interest_confidence(
        totals: dict[str, int], active_days: dict[str, set]
    ) -> dict[str, float]:
        """time_in_category / total_time x consistency (share of active days)."""
        total_time = sum(totals.values())
        if not total_time or not active_days:
            return {}
        distinct_days = len(set().union(*active_days.values()))
        confidence: dict[str, float] = {}
        for category, time_in_category in totals.items():
            share = time_in_category / total_time
            consistency = len(active_days.get(category, set())) / distinct_days
            confidence[category] = round(min(share * consistency, 1.0), 4)
        return confidence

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
        return FrictionDetector().calculate_friction_score(pain_points)
