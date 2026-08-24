"""Activity event ingestion and aggregation endpoints."""

from __future__ import annotations

from datetime import date as Date, datetime, timedelta, timezone
from typing import Annotated, Optional

from fastapi import APIRouter, Depends, Query
from pydantic import BaseModel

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
from app.services.processing import ProcessingService
from app.services.reporting import DailyReportService
from sqlmodel import Session

router = APIRouter(prefix="/activity", tags=["activity"])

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


class DailyReportResponse(BaseModel):
    """Usage summary for a single calendar day."""

    date: str
    total_duration_ms: int
    top_apps: list[ReportAppUsage]
    session_count: int
    peak_hours: list[ReportPeakHour]
    app_switches: int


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
