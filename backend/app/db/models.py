"""SQLModel table definitions for all Nexus database tables.

Schema per docs/02_Implementation_Guide.md Section 1. SQLite stores all
data locally; only metadata and behavioral aggregates are persisted
(never raw personal content).
"""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any, Optional

from sqlalchemy import Column, Index, JSON
from sqlmodel import Field, SQLModel


def _utcnow() -> datetime:
    """Current UTC time as a naive datetime (SQLite-friendly)."""
    return datetime.now(timezone.utc).replace(tzinfo=None)


class User(SQLModel, table=True):
    """A local user profile; single-user system in practice."""

    __tablename__ = "users"

    id: str = Field(primary_key=True)  # UUID
    name: str
    onboarding_complete: bool = False
    observation_start: Optional[datetime] = None
    permissions: Any = Field(
        default_factory=dict,
        sa_column=Column("permissions", JSON, nullable=True),
    )
    observation_days: int = Field(default=14)
    ai_enabled: bool = Field(default=False)
    ai_model: str = Field(default="qwen2.5:7b-instruct")
    created_at: datetime = Field(default_factory=_utcnow)
    updated_at: datetime = Field(default_factory=_utcnow)


class ActivityEvent(SQLModel, table=True):
    """One observed application/window/browser/file activity sample."""

    __tablename__ = "activity_events"
    __table_args__ = (
        Index("idx_activity_timestamp", "timestamp"),
        Index("idx_activity_user_type", "user_id", "event_type"),
        Index("idx_activity_app", "application"),
    )

    id: str = Field(primary_key=True)  # UUID
    user_id: str = Field(foreign_key="users.id")
    event_type: str  # "app_focus" | "window_change" | "browser_visit" | "file_access"
    application: str  # Process name (e.g., "code.exe")
    window_title: Optional[str] = None
    url: Optional[str] = None  # For browser events
    file_path: Optional[str] = None  # For file events
    domain: Optional[str] = None  # For browser events (extracted domain)
    duration_ms: Optional[int] = None  # For app_focus events
    timestamp: datetime = Field(default_factory=_utcnow)
    sequence_id: int = 0  # Ordering within a session
    metadata_: Any = Field(
        default=None,
        sa_column=Column("metadata", JSON, nullable=True),
    )


class BrowserEvent(SQLModel, table=True):
    """Browser metadata visit record linked to its activity event."""

    __tablename__ = "browser_events"
    __table_args__ = (
        Index("idx_browser_domain", "domain"),
    )

    id: str = Field(primary_key=True)  # UUID
    activity_event_id: str = Field(foreign_key="activity_events.id")
    url: str
    domain: str
    title: Optional[str] = None
    visit_duration_ms: Optional[int] = None
    referrer_domain: Optional[str] = None
    is_bookmark: bool = False
    search_query: Optional[str] = None
    timestamp: datetime = Field(default_factory=_utcnow)


class WorkflowPattern(SQLModel, table=True):
    """A detected repeated sequence of applications."""

    __tablename__ = "workflow_patterns"
    __table_args__ = (
        Index("idx_workflow_user_confidence", "user_id", "confidence"),
    )

    id: str = Field(primary_key=True)  # UUID
    user_id: str = Field(foreign_key="users.id")
    name: str
    sequence: Any = Field(sa_column=Column(JSON))  # Ordered list of apps
    frequency: int = 0
    consistency: float = 0.0  # 0.0 - 1.0
    confidence: float = 0.0  # 0.0 - 1.0
    first_seen: datetime = Field(default_factory=_utcnow)
    last_seen: datetime = Field(default_factory=_utcnow)
    avg_duration_ms: Optional[int] = None
    description: Optional[str] = None  # AI-generated description


class BehaviorProfile(SQLModel, table=True):
    """Generated behavior profile snapshot (interests, friction)."""

    __tablename__ = "behavior_profiles"

    id: str = Field(primary_key=True)  # UUID
    user_id: str = Field(foreign_key="users.id")
    interests: Any = Field(sa_column=Column(JSON))  # List of interest strings
    workflows: Any = Field(sa_column=Column(JSON))  # List of workflow IDs
    pain_points: Any = Field(sa_column=Column(JSON))  # List of friction signals
    friction_score: float = 0.0  # 0.0 - 1.0
    profile_data: Any = Field(sa_column=Column(JSON))
    generated_at: datetime = Field(default_factory=_utcnow)
    active: bool = True


class Recommendation(SQLModel, table=True):
    """A recommendation derived from evidence; Nexus never generates code."""

    __tablename__ = "recommendations"
    __table_args__ = (
        Index("idx_recommendations_user_status", "user_id", "status"),
    )

    id: str = Field(primary_key=True)  # UUID
    user_id: str = Field(foreign_key="users.id")
    title: str
    description: str
    category: str  # "app_idea" | "automation" | "workflow_improvement"
    evidence: Any = Field(sa_column=Column(JSON))  # List of evidence references
    confidence: float = 0.0  # 0.0 - 1.0
    potential_benefit: str  # Human-readable (e.g., "5 hours/month")
    status: str = "new"  # "new" | "viewed" | "accepted" | "dismissed"
    dismissed_reason: Optional[str] = None
    created_at: datetime = Field(default_factory=_utcnow)
    updated_at: datetime = Field(default_factory=_utcnow)


class ReportCache(SQLModel, table=True):
    """Cached generated report payload (daily/weekly usage summaries)."""

    __tablename__ = "report_cache"
    __table_args__ = (
        Index("idx_report_cache_lookup", "user_id", "kind", "period_key", unique=True),
    )

    id: str = Field(primary_key=True)  # UUID
    user_id: str = Field(foreign_key="users.id")
    kind: str  # "daily" | "weekly"
    period_key: str  # ISO date of the day (daily) or window start (weekly)
    payload: Any = Field(sa_column=Column(JSON))
    created_at: datetime = Field(default_factory=_utcnow)


class Feedback(SQLModel, table=True):
    """User rating on a recommendation; feeds profile improvement."""

    __tablename__ = "feedback"
    __table_args__ = (
        Index("idx_feedback_rec", "recommendation_id"),
    )

    id: str = Field(primary_key=True)  # UUID
    recommendation_id: str = Field(foreign_key="recommendations.id")
    user_id: str = Field(foreign_key="users.id")
    rating: str  # "useful" | "not_useful" | "ignore"
    comment: Optional[str] = None
    created_at: datetime = Field(default_factory=_utcnow)


class Insight(SQLModel, table=True):
    """One human-readable insight generated from behavior evidence."""

    __tablename__ = "insights"
    __table_args__ = (
        Index("idx_insights_user_created", "user_id", "created_at"),
    )

    id: str = Field(primary_key=True)  # UUID
    user_id: str = Field(foreign_key="users.id")
    title: str
    description: str
    category: str  # "app_idea" | "automation" | "workflow_improvement"
    evidence_ref: Any = Field(sa_column=Column(JSON))  # Evidence references
    confidence: float = Field(default=0.0)  # 0.0 - 1.0 (predictive insights)
    predictive: bool = Field(default=False)
    created_at: datetime = Field(default_factory=_utcnow)


__all__ = [
    "ActivityEvent",
    "BehaviorProfile",
    "BrowserEvent",
    "Feedback",
    "Insight",
    "Recommendation",
    "ReportCache",
    "User",
    "WorkflowPattern",
]
