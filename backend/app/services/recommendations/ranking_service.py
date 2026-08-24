"""Composite scoring and ranking of recommendations.

Implements the Impl Guide Section 11.2 formula:
0.4*confidence + 0.3*benefit + 0.2*relevance + 0.1*feedback.
"""

from __future__ import annotations

from typing import Iterable, Optional

from app.db.models import BehaviorProfile
from app.services.recommendations.templates import RenderedRecommendation

WEIGHT_CONFIDENCE = 0.4
WEIGHT_BENEFIT = 0.3
WEIGHT_RELEVANCE = 0.2
WEIGHT_FEEDBACK = 0.1

# Monthly benefit hours at or above this value normalize to a full 1.0 score.
BENEFIT_CAP_HOURS_PER_MONTH = 12.0

# Neutral relevance/feedback when nothing is known about the user yet.
NEUTRAL_SCORE = 0.5

_FEEDBACK_VALUES = {"useful": 1.0, "ignore": NEUTRAL_SCORE, "not_useful": 0.0}


class RankingService:
    """Scores recommendations by confidence, benefit, relevance, feedback."""

    @staticmethod
    def normalize_benefit(benefit_hours_per_month: float) -> float:
        """Scale monthly benefit hours into the 0.0-1.0 range."""
        if benefit_hours_per_month <= 0:
            return 0.0
        return min(benefit_hours_per_month / BENEFIT_CAP_HOURS_PER_MONTH, 1.0)

    @classmethod
    def historical_feedback(cls, feedback_history: Iterable[str]) -> float:
        """Mean of past rating scores; neutral when no history exists."""
        ratings = [_FEEDBACK_VALUES.get(str(rating), NEUTRAL_SCORE) for rating in feedback_history]
        if not ratings:
            return NEUTRAL_SCORE
        return sum(ratings) / len(ratings)

    @staticmethod
    def user_relevance(text: str, profile: Optional[BehaviorProfile]) -> float:
        """Share of the user's interests mentioned in the rendered text.

        Neutral baseline (NEUTRAL_SCORE) with no profile or interests;
        scales linearly toward 1.0 as interests appear in the text.
        """
        interests = [
            str(name).lower() for name in ((profile.interests or []) if profile else [])
        ]
        if not interests:
            return NEUTRAL_SCORE
        lowered = str(text).lower()
        matched = sum(1 for name in interests if name and name in lowered)
        return round(NEUTRAL_SCORE + (1.0 - NEUTRAL_SCORE) * matched / len(interests), 3)

    @classmethod
    def score_recommendation(
        cls,
        recommendation: RenderedRecommendation,
        profile: Optional[BehaviorProfile],
        feedback_history: Iterable[str],
    ) -> float:
        """Composite score in the 0.0-1.0 range, rounded to 3 decimals."""
        relevance = cls.user_relevance(recommendation.description, profile)
        feedback = cls.historical_feedback(feedback_history)
        score = (
            WEIGHT_CONFIDENCE * recommendation.confidence
            + WEIGHT_BENEFIT * cls.normalize_benefit(recommendation.benefit_hours_per_month)
            + WEIGHT_RELEVANCE * relevance
            + WEIGHT_FEEDBACK * feedback
        )
        return round(min(score, 1.0), 3)

    @classmethod
    def rank(
        cls,
        recommendations: list[RenderedRecommendation],
        profile: Optional[BehaviorProfile],
        feedback_history: Iterable[str],
    ) -> list[RenderedRecommendation]:
        """Recommendations ordered by composite score, highest first."""
        history = list(feedback_history)
        return sorted(
            recommendations,
            key=lambda rec: cls.score_recommendation(rec, profile, history),
            reverse=True,
        )
