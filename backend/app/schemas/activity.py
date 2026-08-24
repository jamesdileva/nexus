"""Request/response schemas for activity endpoints."""

from __future__ import annotations

from datetime import datetime
from typing import Optional

from pydantic import BaseModel, Field


class ActivityEventInput(BaseModel):
    """Client-submitted activity event (user_id is assigned server-side)."""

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


class EventBatchRequest(BaseModel):
    """Batch of activity events submitted by collectors."""

    events: list[ActivityEventInput]


class EventBatchResponse(BaseModel):
    """Accepted/rejected counts for a submitted batch."""

    accepted: int
    rejected: int


class AppUsage(BaseModel):
    """Tracked time for one application."""

    app: str
    duration_ms: int


class ActivityTodayResponse(BaseModel):
    """Today's activity summary."""

    total_duration_ms: int
    top_apps: list[AppUsage]


class DailyTotal(BaseModel):
    """Total tracked time for one calendar day."""

    date: str
    duration_ms: int


class ActivityHistoryResponse(BaseModel):
    """Daily totals plus hour-of-day distribution over N days."""

    daily_totals: list[DailyTotal]
    hourly_pattern: list[int] = Field(description="24 entries, index = hour of day")


class AppBreakdownEntry(BaseModel):
    """Time share for one application over the window."""

    application: str
    category: Optional[str] = None
    total_ms: int
    percentage: float


class AppBreakdownResponse(BaseModel):
    """Time breakdown by application."""

    breakdown: list[AppBreakdownEntry]
