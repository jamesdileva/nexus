"""Activity event ingestion and aggregation endpoints."""

from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends, Query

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
from sqlmodel import Session

router = APIRouter(prefix="/activity", tags=["activity"])

SessionDep = Annotated[Session, Depends(get_session)]
UserIdDep = Annotated[str, Depends(current_user_id)]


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
    summary = ActivityRepository(session).get_today_summary(user_id)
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
    history = ActivityRepository(session).get_history(user_id, days)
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
    rows = ActivityRepository(session).get_app_breakdown(user_id, days)
    total_ms = sum(row["total_ms"] for row in rows)
    breakdown = [
        AppBreakdownEntry(
            application=row["application"],
            category=None,
            total_ms=row["total_ms"],
            percentage=(
                round(row["total_ms"] / total_ms * 100, 2) if total_ms > 0 else 0.0
            ),
        )
        for row in rows
    ]
    return AppBreakdownResponse(breakdown=breakdown)
