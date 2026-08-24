"""Response schemas for behavior profile endpoints."""

from __future__ import annotations

from datetime import datetime
from typing import Any, Optional

from pydantic import BaseModel, ConfigDict


class ProfileResponse(BaseModel):
    """Current behavior profile (empty structure when none generated yet)."""

    interests: list[Any]
    interest_confidence: dict[str, float] = {}
    workflows: list[Any]
    pain_points: list[Any]
    friction_score: float
    generated_at: Optional[datetime] = None


class WorkflowRead(BaseModel):
    """A detected repeated application sequence."""

    model_config = ConfigDict(from_attributes=True)

    id: str
    name: str
    sequence: list[str]
    frequency: int
    consistency: float
    confidence: float
    first_seen: datetime
    last_seen: datetime
    avg_duration_ms: Optional[int] = None
    description: Optional[str] = None


class WorkflowsResponse(BaseModel):
    """All detected workflow patterns for the user."""

    workflows: list[WorkflowRead]


class FrictionPointsResponse(BaseModel):
    """Friction signals detected in the latest profile."""

    friction_points: list[Any]
