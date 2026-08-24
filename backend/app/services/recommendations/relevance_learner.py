"""Feedback-driven relevance learning (Sprint 26).

Derives per-category and per-friction-type preference scores from recorded
feedback and converts them into relevance adjustments consumed by
RankingService. Learning values treat "ignore" like "not_useful" (both mean
"less like this"), so an all-ignore history still suppresses similar drafts.

Friction types are recovered from each recommendation's first evidence entry,
which the template renderer writes as "{friction_type}: {context}".
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Optional

from sqlmodel import Session, select

from app.db.models import Feedback, Recommendation

# Numeric rating values used when averaging feedback into preference scores.
RATING_VALUES = {"useful": 1.0, "ignore": 0.0, "not_useful": 0.0}

# Scores above this lean positive (+USEFUL_BOOST); below it, negative.
NEUTRAL_SCORE = 0.5

USEFUL_BOOST = 0.1
NEGATIVE_PENALTY = -0.15


@dataclass
class PreferenceWeights:
    """Average feedback score per category and per friction type."""

    categories: dict[str, float] = field(default_factory=dict)
    friction_types: dict[str, float] = field(default_factory=dict)

    @staticmethod
    def _delta(score: float) -> float:
        """Directional adjustment implied by one group's average score."""
        if score > NEUTRAL_SCORE:
            return USEFUL_BOOST
        if score < NEUTRAL_SCORE:
            return NEGATIVE_PENALTY
        return 0.0

    def adjustment_for(self, category: str, friction_type: str) -> float:
        """Combined relevance delta for a draft's category and friction type."""
        total = 0.0
        if category in self.categories:
            total += self._delta(self.categories[category])
        if friction_type in self.friction_types:
            total += self._delta(self.friction_types[friction_type])
        return round(total, 3)


def _average(values: list[float]) -> float:
    """Mean rounded to three decimals."""
    return round(sum(values) / len(values), 3)


class RelevanceLearner:
    """Learns user preferences from feedback and adjusts ranking relevance."""

    def __init__(self, session: Session) -> None:
        self.session = session
        self._user_id = ""

    def adjust_user_preferences(self, user_id: str) -> PreferenceWeights:
        """Compute the user's preference weights from accumulated feedback."""
        self._user_id = user_id
        statement = (
            select(Feedback.rating, Recommendation.category, Recommendation.evidence)
            .join(Recommendation, Feedback.recommendation_id == Recommendation.id)
            .where(Recommendation.user_id == user_id)
        )
        category_values: dict[str, list[float]] = {}
        friction_values: dict[str, list[float]] = {}
        for rating, category, evidence in self.session.exec(statement).all():
            value = RATING_VALUES.get(str(rating))
            if value is None:
                continue
            category_values.setdefault(str(category), []).append(value)
            friction_type = self._friction_type_of(evidence)
            if friction_type:
                friction_values.setdefault(friction_type, []).append(value)
        return PreferenceWeights(
            categories={name: _average(vals) for name, vals in category_values.items()},
            friction_types={
                name: _average(vals) for name, vals in friction_values.items()
            },
        )

    def _category_feedback_score(self, category: str) -> Optional[float]:
        """Average rating value recorded for one category; None without data."""
        weights = self.adjust_user_preferences(self._user_id)
        return weights.categories.get(category)

    def _friction_type_feedback_score(self, friction_type: str) -> Optional[float]:
        """Average rating value recorded for one friction type; None if unknown."""
        weights = self.adjust_user_preferences(self._user_id)
        return weights.friction_types.get(friction_type)

    @staticmethod
    def _friction_type_of(evidence: object) -> Optional[str]:
        """Friction type encoded in the first evidence entry, if any."""
        entries = evidence if isinstance(evidence, list) else []
        if not entries:
            return None
        head = str(entries[0]).split(":", 1)[0].strip()
        return head or None
