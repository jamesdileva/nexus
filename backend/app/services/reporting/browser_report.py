"""BrowserReportService: browser aggregates for daily and weekly reports."""

from __future__ import annotations

from datetime import date as Date, datetime, timedelta, timezone
from typing import Any, Optional

from app.repositories.activity import ActivityRepository
from app.services.collector.browser_collector import (
    BrowserCollector,
    load_domain_categories,
)
from sqlmodel import Session

TOP_DOMAINS_LIMIT = 5


class BrowserReportService:
    """Aggregates browser metadata over a period: domains, searches, bookmarks.

    All figures derive from browser_events joined to their owning user via
    activity_events; no page content is read, only visit metadata.
    """

    def __init__(
        self,
        session: Session,
        today: Optional[Date] = None,
        categories: Optional[dict[str, Any]] = None,
    ) -> None:
        self.session = session
        self.repository = ActivityRepository(session)
        self.today = today or datetime.now(timezone.utc).date()
        self._categories = (
            categories if categories is not None else load_domain_categories()
        )

    def get_daily_browser_report(self, user_id: str, date: Date) -> dict:
        """Browser summary for one calendar day (UTC)."""
        start = datetime(date.year, date.month, date.day)
        summary = self.summarize_range(
            user_id, start, start + timedelta(days=1) - timedelta(microseconds=1)
        )
        return {"date": date.isoformat(), **summary}

    def get_weekly_browser_report(self, user_id: str, start_date: Date) -> dict:
        """Browser summary for the 7 days starting at `start_date`, with trend."""
        window_end = start_date + timedelta(days=6)
        summary = self.weekly_section(user_id, start_date)
        return {
            "start_date": start_date.isoformat(),
            "end_date": window_end.isoformat(),
            **summary,
        }

    def weekly_section(self, user_id: str, start_date: Date) -> dict:
        """Aggregates plus per-day browsing trend for the 7-day window."""
        start = datetime(start_date.year, start_date.month, start_date.day)
        end = start + timedelta(days=7) - timedelta(microseconds=1)

        rows = self.repository.get_browser_events_in_range(user_id, start, end)
        summary = self._summarize(user_id, rows)

        days = [start_date + timedelta(days=offset) for offset in range(7)]
        per_day: dict[Date, int] = {day: 0 for day in days}
        for row in rows:
            per_day[row["timestamp"].date()] += row["visit_duration_ms"]
        summary["daily_totals"] = [
            {"date": day.isoformat(), "duration_ms": per_day[day]} for day in days
        ]
        return summary

    def summarize_range(self, user_id: str, start: datetime, end: datetime) -> dict:
        """Core aggregates for [start, end]: totals, top domains, categories."""
        rows = self.repository.get_browser_events_in_range(user_id, start, end)
        return self._summarize(user_id, rows)

    def _summarize(self, user_id: str, rows: list[dict]) -> dict:
        visits_per_domain: dict[str, int] = {}
        duration_per_domain: dict[str, int] = {}
        queries: list[str] = []
        total_browsing_ms = 0
        bookmark_count = 0
        for row in rows:
            total_browsing_ms += row["visit_duration_ms"]
            if row["is_bookmark"]:
                bookmark_count += 1
            domain = row["domain"]
            visits_per_domain[domain] = visits_per_domain.get(domain, 0) + 1
            duration_per_domain[domain] = (
                duration_per_domain.get(domain, 0) + row["visit_duration_ms"]
            )
            if row["search_query"]:
                queries.append(row["search_query"])

        ranked_domains = sorted(
            visits_per_domain,
            key=lambda domain: (-duration_per_domain[domain], domain),
        )[:TOP_DOMAINS_LIMIT]
        counts = BrowserCollector(user_id, categories=self._categories).categorize_queries(
            queries
        )
        return {
            "total_browsing_ms": total_browsing_ms,
            "visit_count": len(rows),
            "bookmark_count": bookmark_count,
            "top_domains": [
                {
                    "domain": domain,
                    "visits": visits_per_domain[domain],
                    "duration_ms": duration_per_domain[domain],
                }
                for domain in ranked_domains
            ],
            "search_categories": [
                {"category": category, "count": count}
                for category, count in counts.items()
            ],
        }
