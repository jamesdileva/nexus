"""ActivityEvent persistence and aggregation queries."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
from typing import Optional
from uuid import uuid4

from pydantic import BaseModel
from sqlmodel import func, select

from app.db.models import ActivityEvent
from app.repositories.base import BaseRepository


class ActivityEventCreate(BaseModel):
    """Payload for inserting a new activity event."""

    user_id: str
    event_type: str
    application: str
    window_title: Optional[str] = None
    url: Optional[str] = None
    file_path: Optional[str] = None
    domain: Optional[str] = None
    duration_ms: Optional[int] = None
    timestamp: Optional[datetime] = None
    sequence_id: int = 0
    metadata_: Optional[dict] = None


def _utcnow() -> datetime:
    return datetime.now(timezone.utc).replace(tzinfo=None)


def _start_of_today(now: datetime) -> datetime:
    return now.replace(hour=0, minute=0, second=0, microsecond=0)


class ActivityRepository(BaseRepository):
    """CRUD + aggregation for activity events."""

    def _to_model(self, event: ActivityEventCreate) -> ActivityEvent:
        data = event.model_dump()
        if data.get("timestamp") is None:
            data["timestamp"] = _utcnow()
        return ActivityEvent(id=str(uuid4()), **data)

    def create_event(self, event: ActivityEventCreate) -> ActivityEvent:
        model = self._to_model(event)
        self.session.add(model)
        self.session.commit()
        self.session.refresh(model)
        return model

    def bulk_create(self, events: list[ActivityEventCreate]) -> list[ActivityEvent]:
        models = [self._to_model(event) for event in events]
        self.session.add_all(models)
        self.session.commit()
        return models

    def get_today_summary(self, user_id: str) -> dict[str, int]:
        """Total tracked duration per application since local midnight (UTC)."""
        statement = (
            select(ActivityEvent.application, func.coalesce(func.sum(ActivityEvent.duration_ms), 0))
            .where(
                ActivityEvent.user_id == user_id,
                ActivityEvent.timestamp >= _start_of_today(_utcnow()),
            )
            .group_by(ActivityEvent.application)
        )
        rows = self.session.exec(statement).all()
        return {application: int(total) for application, total in rows}

    def get_history(self, user_id: str, days: int) -> dict[str, dict]:
        """Daily totals plus hour-of-day distribution over the last `days` days."""
        cutoff = _start_of_today(_utcnow()) - timedelta(days=days - 1)
        events = self.session.exec(
            select(ActivityEvent).where(
                ActivityEvent.user_id == user_id,
                ActivityEvent.timestamp >= cutoff,
            )
        ).all()

        daily: dict[str, int] = {}
        hourly: dict[int, int] = {}
        for event in events:
            day_key = event.timestamp.date().isoformat()
            duration = event.duration_ms or 0
            daily[day_key] = daily.get(day_key, 0) + duration
            hourly[event.timestamp.hour] = hourly.get(event.timestamp.hour, 0) + duration
        return {
            "daily": dict(sorted(daily.items())),
            "hourly": {str(hour): total for hour, total in sorted(hourly.items())},
        }

    def get_app_breakdown(self, user_id: str, days: int) -> list[dict]:
        """Time per application over the last `days` days, most-used first."""
        cutoff = _utcnow() - timedelta(days=days)
        statement = (
            select(
                ActivityEvent.application,
                func.coalesce(func.sum(ActivityEvent.duration_ms), 0),
                func.count(ActivityEvent.id),
            )
            .where(
                ActivityEvent.user_id == user_id,
                ActivityEvent.timestamp >= cutoff,
            )
            .group_by(ActivityEvent.application)
            .order_by(func.sum(ActivityEvent.duration_ms).desc())
        )
        rows = self.session.exec(statement).all()
        return [
            {"application": application, "total_ms": int(total_ms), "events": count}
            for application, total_ms, count in rows
        ]

    def get_events_for_analysis(
        self, user_id: str, start: datetime, end: datetime
    ) -> list[ActivityEvent]:
        """Events within [start, end], in chronological order."""
        statement = (
            select(ActivityEvent)
            .where(
                ActivityEvent.user_id == user_id,
                ActivityEvent.timestamp >= start,
                ActivityEvent.timestamp <= end,
            )
            .order_by(ActivityEvent.timestamp, ActivityEvent.sequence_id)
        )
        return list(self.session.exec(statement).all())

    def get_events_by_date_range(
        self, user_id: str, start: datetime, end: datetime
    ) -> list[ActivityEvent]:
        """Events within [start, end], chronological (report generation)."""
        return self.get_events_for_analysis(user_id, start, end)

    def get_app_sequence(
        self, user_id: str, start: datetime, end: datetime
    ) -> list[ActivityEvent]:
        """app_focus events within [start, end], chronological (pattern mining)."""
        statement = (
            select(ActivityEvent)
            .where(
                ActivityEvent.user_id == user_id,
                ActivityEvent.event_type == "app_focus",
                ActivityEvent.timestamp >= start,
                ActivityEvent.timestamp <= end,
            )
            .order_by(ActivityEvent.timestamp, ActivityEvent.sequence_id)
        )
        return list(self.session.exec(statement).all())

    def get_count(self, user_id: str) -> int:
        """Total number of events recorded for the user."""
        statement = select(func.count()).select_from(ActivityEvent).where(
            ActivityEvent.user_id == user_id
        )
        return int(self.session.exec(statement).one())
