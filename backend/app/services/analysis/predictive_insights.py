"""PredictiveInsightsService: time-triggered predictions from temporal patterns.

Rule-based (no LLM dependency) so predictions work with AI disabled and
remain fully evidence-backed: every insight cites the observed
first-focus-per-day histogram that produced it.
"""

from __future__ import annotations

from collections import Counter
from datetime import datetime, timedelta, timezone
from typing import Any

from sqlmodel import Session

from app.db.models import Insight
from app.repositories.activity import ActivityRepository
from app.repositories.insights import InsightCreate, InsightRepository


def _utcnow() -> datetime:
    return datetime.now(timezone.utc).replace(tzinfo=None)


class PredictiveInsightsService:
    """Predicts upcoming needs from hour-of-day start patterns."""

    WINDOW_DAYS = 30
    MIN_DISTINCT_DAYS = 3
    CONCENTRATION_THRESHOLD = 0.6
    MAX_PREDICTIONS = 5
    CATEGORY = "automation"

    def __init__(self, session: Session, window_days: int = WINDOW_DAYS) -> None:
        self.session = session
        self.window_days = window_days

    def generate_predictions(self, user_id: str) -> list[Insight]:
        """Persist one prediction per clustered application start pattern."""
        candidates = self._start_patterns(user_id)
        known_titles = InsightRepository(self.session).existing_titles(user_id)
        repository = InsightRepository(self.session)
        created: list[Insight] = []
        for candidate in candidates[: self.MAX_PREDICTIONS]:
            if candidate["title"] in known_titles:
                continue  # idempotent re-runs never duplicate a prediction
            created.append(repository.create(InsightCreate(**candidate)))
        return created

    def _start_patterns(self, user_id: str) -> list[dict[str, Any]]:
        """Candidate predictions sorted by sample size, then app name."""
        now = _utcnow()
        events = ActivityRepository(self.session).get_app_sequence(
            user_id, now - timedelta(days=self.window_days), now
        )
        first_focus: dict[str, dict[Any, int]] = {}
        for event in events:
            per_day = first_focus.setdefault(event.application, {})
            day = event.timestamp.date()
            per_day.setdefault(day, event.timestamp.hour)

        candidates: list[tuple[int, dict[str, Any]]] = []
        for application in sorted(first_focus):
            starts = first_focus[application]
            total_days = len(starts)
            histogram = Counter(starts.values())
            top_hour, top_count = sorted(histogram.items(), key=lambda item: (-item[1], item[0]))[0]
            concentration = top_count / total_days
            if (
                total_days < self.MIN_DISTINCT_DAYS
                or concentration < self.CONCENTRATION_THRESHOLD
            ):
                continue
            confidence = round(concentration * min(1.0, total_days / 10), 2)
            title = f"{application} typically starts around {top_hour:02d}:00"
            description = (
                f"First focus lands in the {top_hour:02d}:00 hour on "
                f"{top_count} of {total_days} active days (UTC). Consider a "
                f"workspace launcher or scheduled automation so "
                f"{application} is ready before you need it."
            )
            candidates.append(
                (
                    total_days,
                    {
                        "user_id": user_id,
                        "title": title,
                        "description": description,
                        "category": self.CATEGORY,
                        "evidence_ref": [
                            (
                                f"activity_events:first_focus app={application} "
                                f"hour={top_hour} days={top_count}/{total_days} "
                                f"window_days={self.window_days}"
                            )
                        ],
                        "confidence": confidence,
                        "predictive": True,
                    },
                )
            )
        candidates.sort(key=lambda item: (-item[0], item[1]["title"]))
        return [payload for _, payload in candidates]
