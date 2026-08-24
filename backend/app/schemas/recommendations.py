"""Request/response schemas for recommendation and feedback endpoints."""

from __future__ import annotations

from datetime import datetime
from typing import Any, Literal, Optional

from pydantic import BaseModel, ConfigDict

RecommendationStatus = Literal["new", "viewed", "accepted", "dismissed"]
FeedbackRating = Literal["useful", "not_useful", "ignore"]


class RecommendationRead(BaseModel):
    """A single recommendation as returned by the API."""

    model_config = ConfigDict(from_attributes=True)

    id: str
    title: str
    description: str
    category: str
    evidence: list[Any]
    confidence: float
    potential_benefit: str
    status: RecommendationStatus = "new"
    dismissed_reason: Optional[str] = None
    created_at: datetime
    updated_at: datetime


class RecommendationListResponse(BaseModel):
    """Page of recommendations plus the count still marked new."""

    recommendations: list[RecommendationRead]
    total_new: int


class GenerateRecommendationsResponse(BaseModel):
    """Result of one recommendation-generation pass."""

    generated: int
    recommendations: list[RecommendationRead]


class StatusUpdateRequest(BaseModel):
    """Status transition for a recommendation."""

    status: RecommendationStatus
    dismissed_reason: Optional[str] = None


class StatusUpdateResponse(BaseModel):
    """Result of a recommendation status transition."""

    model_config = ConfigDict(from_attributes=True)

    id: str
    status: RecommendationStatus


class FeedbackRequest(BaseModel):
    """User feedback on a recommendation."""

    recommendation_id: str
    rating: FeedbackRating
    comment: Optional[str] = None


class FeedbackCreatedResponse(BaseModel):
    """Confirmation of stored feedback."""

    id: str
    recommendation_id: str
    rating: FeedbackRating


class FeedbackEntryRead(BaseModel):
    """One recorded rating joined with its recommendation context."""

    id: str
    recommendation_id: str
    recommendation_title: str
    category: str
    rating: FeedbackRating
    comment: Optional[str] = None
    created_at: datetime


class FeedbackHistoryResponse(BaseModel):
    """All feedback recorded by the current user, newest first."""

    entries: list[FeedbackEntryRead]
