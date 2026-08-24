"""Activity event ingestion and aggregation endpoints."""

from __future__ import annotations

from datetime import date as Date, datetime, timedelta, timezone
from pathlib import Path
from typing import Annotated, Optional

from fastapi import APIRouter, Depends, Query
from pydantic import BaseModel, Field

from app.api.v1.onboarding import current_user_id
from app.db.connection import get_session
from app.repositories.activity import ActivityEventCreate, ActivityRepository
from app.schemas.activity import (
    ActivityHistoryResponse,
    ActivityTodayResponse,
    AppBreakdownEntry,
    AppBreakdownResponse,
    AppUsage,
    DailyTotal,
    EventBatchRequest,
    EventBatchResponse,
)
from app.services.collector.browser_collector import BrowserCollector
from app.services.processing import ProcessingService
from app.services.reporting import DailyReportService
from sqlmodel import Session

router = APIRouter(prefix="/activity", tags=["activity"])
browser_router = APIRouter(prefix="/browser", tags=["browser"])

SessionDep = Annotated[Session, Depends(get_session)]
UserIdDep = Annotated[str, Depends(current_user_id)]


class ReportAppUsage(BaseModel):
    """Tracked time for one application within a report."""

    app: str
    duration_ms: int


class ReportPeakHour(BaseModel):
    """Tracked time for one hour of day within a report."""

    hour: int
    duration_ms: int


class BrowserReportDomain(BaseModel):
    """Browsing time and visit count for one domain within a report."""

    domain: str
    visits: int
    duration_ms: int


class BrowserSearchCategory(BaseModel):
    """Number of searches falling in one interest category within a report."""

    category: str
    count: int


class BrowserTrendTotal(BaseModel):
    """Browsing time for one day of a report window."""

    date: str
    duration_ms: int


class BrowserReportSection(BaseModel):
    """Browser metadata summary attached to a usage report."""

    total_browsing_ms: int
    visit_count: int
    bookmark_count: int
    top_domains: list[BrowserReportDomain]
    search_categories: list[BrowserSearchCategory]


class BrowserWeeklySection(BrowserReportSection):
    """Browser summary plus per-day trend for a multi-day report."""

    daily_totals: list[BrowserTrendTotal]


class DailyReportResponse(BaseModel):
    """Usage summary for a single calendar day."""

    date: str
    total_duration_ms: int
    top_apps: list[ReportAppUsage]
    session_count: int
    peak_hours: list[ReportPeakHour]
    app_switches: int
    browser: Optional[BrowserReportSection] = None


class DailyReportTotal(BaseModel):
    """Total tracked time for one day of a report window."""

    date: str
    duration_ms: int


class WeeklyReportResponse(BaseModel):
    """Usage summary aggregated over 7 days."""

    start_date: str
    end_date: str
    total_duration_ms: int
    top_apps: list[ReportAppUsage]
    session_count: int
    peak_hours: list[ReportPeakHour]
    app_switches: int
    daily_totals: list[DailyReportTotal]
    browser: Optional[BrowserWeeklySection] = None


def _utc_today() -> Date:
    return datetime.now(timezone.utc).date()


@router.post("/events/", response_model=EventBatchResponse)
def submit_events(
    batch: EventBatchRequest,
    session: SessionDep,
    user_id: UserIdDep,
) -> EventBatchResponse:
    """Store a batch of activity events; the user is assigned server-side."""
    stamped = [
        ActivityEventCreate.model_validate(
            {**event.model_dump(), "user_id": user_id}
        )
        for event in batch.events
    ]
    repository = ActivityRepository(session)
    repository.bulk_create(stamped)
    return EventBatchResponse(accepted=len(stamped), rejected=0)


@router.get("/today", response_model=ActivityTodayResponse)
def activity_today(
    session: SessionDep,
    user_id: UserIdDep,
) -> ActivityTodayResponse:
    """Today's total tracked time and per-application usage."""
    summary = ProcessingService(session).get_today_summary(user_id)
    top_apps = [
        AppUsage(app=application, duration_ms=duration_ms)
        for application, duration_ms in sorted(
            summary.items(), key=lambda item: item[1], reverse=True
        )
    ]
    return ActivityTodayResponse(
        total_duration_ms=sum(summary.values()),
        top_apps=top_apps,
    )


@router.get("/history", response_model=ActivityHistoryResponse)
def activity_history(
    session: SessionDep,
    user_id: UserIdDep,
    days: Annotated[int, Query(ge=1, le=90)] = 7,
) -> ActivityHistoryResponse:
    """Daily totals and hour-of-day distribution over the last `days` days."""
    history = ProcessingService(session).get_history(user_id, days)
    hourly = history["hourly"]
    return ActivityHistoryResponse(
        daily_totals=[
            DailyTotal(date=date, duration_ms=total)
            for date, total in history["daily"].items()
        ],
        hourly_pattern=[int(hourly.get(str(hour), 0)) for hour in range(24)],
    )


@router.get("/app-breakdown", response_model=AppBreakdownResponse)
def app_breakdown(
    session: SessionDep,
    user_id: UserIdDep,
    days: Annotated[int, Query(ge=1, le=90)] = 7,
) -> AppBreakdownResponse:
    """Time share per application over the last `days` days."""
    rows = ProcessingService(session).get_app_breakdown(user_id, days)
    breakdown = [
        AppBreakdownEntry(
            application=row["application"],
            category=row["category"],
            total_ms=row["total_ms"],
            percentage=row["percentage"],
        )
        for row in rows
    ]
    return AppBreakdownResponse(breakdown=breakdown)


@router.get("/report", response_model=DailyReportResponse)
def activity_report(
    session: SessionDep,
    user_id: UserIdDep,
    date: Annotated[Optional[Date], Query(description="Report day (ISO, default today)")] = None,
) -> DailyReportResponse:
    """Usage report for one day: total time, top apps, sessions, peaks, switches."""
    report = DailyReportService(session).generate_daily_report(
        user_id, date or _utc_today()
    )
    return DailyReportResponse(**report)


@router.get("/weekly", response_model=WeeklyReportResponse)
def activity_weekly(
    session: SessionDep,
    user_id: UserIdDep,
    start: Annotated[
        Optional[Date], Query(description="Window start day (ISO, default 6 days ago)")
    ] = None,
) -> WeeklyReportResponse:
    """Usage report aggregated over the 7 days starting at `start`."""
    start_date = start or (_utc_today() - timedelta(days=6))
    report = DailyReportService(session).generate_weekly_report(user_id, start_date)
    return WeeklyReportResponse(**report)


class BrowserCollectRequest(BaseModel):
    """Manual browser collection trigger (profile dirs optional)."""

    days: int = Field(default=7, ge=1, le=90)
    profile_dirs: Optional[list[Path]] = None


class BrowserCollectResponse(BaseModel):
    """Rows stored by one collection pass."""

    history: int
    bookmarks: int


class TopDomainEntry(BaseModel):
    """Visit stats for one domain."""

    domain: str
    visit_count: int
    avg_duration_ms: int


class TopDomainsResponse(BaseModel):
    """Most-visited domains over a window."""

    domains: list[TopDomainEntry]


class BookmarkEntry(BaseModel):
    """One stored bookmark (metadata only)."""

    title: Optional[str] = None
    domain: str


class BookmarksResponse(BaseModel):
    """Stored bookmarks for the user."""

    bookmarks: list[BookmarkEntry]


class SearchCategoryCount(BaseModel):
    """Number of search queries falling in one interest category."""

    category: str
    count: int


class SearchQueriesResponse(BaseModel):
    """Search queries grouped by interest category."""

    categories: list[SearchCategoryCount]


@browser_router.post("/collect", response_model=BrowserCollectResponse)
def collect_browser_data(
    body: BrowserCollectRequest,
    session: SessionDep,
    user_id: UserIdDep,
) -> BrowserCollectResponse:
    """Trigger a manual browser metadata collection pass."""
    collector = BrowserCollector(user_id, profile_dirs=body.profile_dirs)
    counts = collector.collect(session, days=body.days)
    return BrowserCollectResponse(**counts)


@browser_router.get("/domains/top", response_model=TopDomainsResponse)
def top_domains(
    session: SessionDep,
    user_id: UserIdDep,
    days: Annotated[int, Query(ge=1, le=90)] = 7,
    limit: Annotated[int, Query(ge=1, le=100)] = 10,
) -> TopDomainsResponse:
    """Most-visited domains over the last `days` days."""
    rows = ActivityRepository(session).top_domains(user_id, days, limit)
    return TopDomainsResponse(
        domains=[TopDomainEntry(**row) for row in rows]
    )


@browser_router.get("/bookmarks", response_model=BookmarksResponse)
def browser_bookmarks(
    session: SessionDep,
    user_id: UserIdDep,
) -> BookmarksResponse:
    """Stored bookmark titles and domains (no page content)."""
    rows = ActivityRepository(session).get_bookmarks(user_id)
    return BookmarksResponse(bookmarks=[BookmarkEntry(**row) for row in rows])


@browser_router.get("/search-queries", response_model=SearchQueriesResponse)
def search_queries(
    session: SessionDep,
    user_id: UserIdDep,
    days: Annotated[int, Query(ge=1, le=90)] = 7,
) -> SearchQueriesResponse:
    """Search terms from the window grouped by interest category."""
    repository = ActivityRepository(session)
    collector = BrowserCollector(user_id)
    counts = collector.categorize_queries(repository.get_search_queries(user_id, days))
    return SearchQueriesResponse(
        categories=[
            SearchCategoryCount(category=category, count=count)
            for category, count in counts.items()
        ]
    )
