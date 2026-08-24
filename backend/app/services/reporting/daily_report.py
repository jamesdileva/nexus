"""DailyReportService: daily and weekly usage summaries from activity events."""

from __future__ import annotations

import uuid
from datetime import date as Date, datetime, timedelta, timezone
from typing import Any, Optional

from app.db.models import ReportCache
from app.repositories.activity import ActivityRepository
from app.services.processing import ProcessingService
from app.services.reporting.browser_report import BrowserReportService
from sqlmodel import Session, select

TOP_APPS_LIMIT = 5
PEAK_HOURS_LIMIT = 3


class DailyReportService:
    """Builds daily/weekly reports: totals, top apps, sessions, peaks, switches.

    Completed periods are cached in the database (report_cache) and served
    from cache on subsequent calls; the current day is always recomputed.
    Every report carries a browser section built by BrowserReportService.
    """

    def __init__(
        self,
        session: Session,
        today: Optional[Date] = None,
        browser_service: Optional[BrowserReportService] = None,
    ) -> None:
        self.session = session
        self.repository = ActivityRepository(session)
        self.today = today or datetime.now(timezone.utc).date()
        self.browser_reports = browser_service or BrowserReportService(
            session, today=self.today
        )

    def generate_daily_report(self, user_id: str, date: Date) -> dict:
        """Usage summary for a single calendar day (UTC)."""
        return self._generate(
            user_id,
            kind="daily",
            period_key=date.isoformat(),
            start=datetime(date.year, date.month, date.day),
            end=datetime(date.year, date.month, date.day)
            + timedelta(days=1)
            - timedelta(microseconds=1),
            complete=date < self.today,
            extra={"date": date.isoformat()},
            browser_enrich=lambda uid, s, e: self.browser_reports.summarize_range(uid, s, e),
        )

    def generate_weekly_report(self, user_id: str, start_date: Date) -> dict:
        """Aggregation of the 7 days starting at `start_date`."""
        window_end = start_date + timedelta(days=6)
        start = datetime(start_date.year, start_date.month, start_date.day)

        def _daily_totals(events: list) -> list[dict[str, Any]]:
            per_day: dict[str, int] = {}
            for event in events:
                day_key = event.timestamp.date().isoformat()
                per_day[day_key] = per_day.get(day_key, 0) + (event.duration_ms or 0)
            days = [start_date + timedelta(days=offset) for offset in range(7)]
            return [
                {"date": day.isoformat(), "duration_ms": per_day.get(day.isoformat(), 0)}
                for day in days
            ]

        report = self._generate(
            user_id,
            kind="weekly",
            period_key=start_date.isoformat(),
            start=start,
            end=start + timedelta(days=7) - timedelta(microseconds=1),
            complete=window_end < self.today,
            extra={
                "start_date": start_date.isoformat(),
                "end_date": window_end.isoformat(),
            },
            enrich=_daily_totals,
            browser_enrich=lambda uid, s, e: self.browser_reports.weekly_section(
                uid, start_date
            ),
        )
        return report

    def _generate(
        self,
        user_id: str,
        kind: str,
        period_key: str,
        start: datetime,
        end: datetime,
        complete: bool,
        extra: dict,
        enrich=None,
        browser_enrich=None,
    ) -> dict:
        if complete:
            cached = self._load_cached(user_id, kind, period_key)
            if cached is not None:
                return cached

        events = self.repository.get_events_by_date_range(user_id, start, end)
        summary = self._summarize(events)
        report = {**extra, **summary}
        if enrich is not None:
            report["daily_totals"] = enrich(events)
        if browser_enrich is not None:
            report["browser"] = browser_enrich(user_id, start, end)
        if complete:
            self._store(user_id, kind, period_key, report)
        return report

    def _load_cached(self, user_id: str, kind: str, period_key: str) -> Optional[dict]:
        statement = select(ReportCache).where(
            ReportCache.user_id == user_id,
            ReportCache.kind == kind,
            ReportCache.period_key == period_key,
        )
        row = self.session.exec(statement).first()
        return None if row is None else dict(row.payload)

    def _store(self, user_id: str, kind: str, period_key: str, report: dict) -> None:
        statement = select(ReportCache).where(
            ReportCache.user_id == user_id,
            ReportCache.kind == kind,
            ReportCache.period_key == period_key,
        )
        row = self.session.exec(statement).first()
        if row is None:
            row = ReportCache(
                id=str(uuid.uuid4()),
                user_id=user_id,
                kind=kind,
                period_key=period_key,
            )
            self.session.add(row)
        row.payload = report
        row.created_at = datetime.now(timezone.utc).replace(tzinfo=None)
        self.session.commit()

    def _summarize(self, events: list) -> dict:
        ordered = sorted(events, key=lambda event: event.timestamp)
        per_app: dict[str, int] = {}
        hourly: dict[int, int] = {}
        total_ms = 0
        for event in ordered:
            duration = event.duration_ms or 0
            total_ms += duration
            per_app[event.application] = per_app.get(event.application, 0) + duration
            hourly[event.timestamp.hour] = hourly.get(event.timestamp.hour, 0) + duration

        top_apps = [
            {"app": application, "duration_ms": duration}
            for application, duration in sorted(
                per_app.items(), key=lambda item: (-item[1], item[0])
            )[:TOP_APPS_LIMIT]
        ]
        peak_hours = [
            {"hour": hour, "duration_ms": duration}
            for hour, duration in sorted(
                hourly.items(), key=lambda item: (-item[1], item[0])
            )[:PEAK_HOURS_LIMIT]
        ]
        app_switches = 0
        previous: Optional[object] = None
        for event in ordered:
            if (
                previous is not None
                and event.timestamp.date() == previous.timestamp.date()
                and event.application != previous.application
            ):
                app_switches += 1
            previous = event
        session_count = len(ProcessingService.detect_sessions(ordered))
        return {
            "total_duration_ms": total_ms,
            "top_apps": top_apps,
            "session_count": session_count,
            "peak_hours": peak_hours,
            "app_switches": app_switches,
        }
