"""OpportunityEngineService: friction-driven recommendation generation.

For each friction signal in the user's behavior profile, matches an
opportunity template, renders it with signal-specific data, ranks drafts
by composite score, filters out already-known titles (including dismissed
recommendations), and persists the survivors.
"""

from __future__ import annotations

from typing import Optional

from sqlmodel import Session, select

from app.db.models import BehaviorProfile, Feedback, Recommendation
from app.repositories.behavior import BehaviorRepository
from app.repositories.recommendations import (
    RecommendationCreate,
    RecommendationRepository,
)
from app.services.recommendations.ranking_service import RankingService
from app.services.recommendations.relevance_learner import (
    PreferenceWeights,
    RelevanceLearner,
)
from app.services.recommendations.templates import (
    RenderedRecommendation,
    TemplateEngine,
)


class NoBehaviorProfileError(RuntimeError):
    """Raised when no behavior profile exists for the user yet."""


class OpportunityEngineService:
    """Generates ranked recommendations from observed friction signals."""

    def __init__(self, session: Session) -> None:
        self.session = session
        self.engine = TemplateEngine()
        self.ranking = RankingService()
        self.learner = RelevanceLearner(session)

    def generate_recommendations(self, user_id: str) -> list[Recommendation]:
        """Run one generation pass and persist the resulting recommendations."""
        profile = BehaviorRepository(self.session).get_latest_profile(user_id)
        if profile is None:
            raise NoBehaviorProfileError("No behavior profile has been generated yet")
        history = self._feedback_history(user_id)
        weights = self.learner.adjust_user_preferences(user_id)
        drafts = self._render_drafts(profile)
        ranked = self._dedupe_drafts(
            self._rank_recommendations(drafts, profile, history, weights)
        )
        repository = RecommendationRepository(self.session)
        return [
            repository.create(
                RecommendationCreate(
                    user_id=user_id,
                    title=draft.title,
                    description=draft.description,
                    category=draft.category,
                    evidence=list(draft.evidence),
                    confidence=draft.confidence,
                    potential_benefit=draft.potential_benefit,
                )
            )
            for draft in self._filter_existing(ranked, user_id)
        ]

    def _render_drafts(self, profile: BehaviorProfile) -> list[RenderedRecommendation]:
        """Match and render one draft per recognized friction signal."""
        drafts: list[RenderedRecommendation] = []
        for signal in profile.pain_points or []:
            template = self.engine.match_template(signal)
            if template is None:
                continue
            drafts.append(self.engine.render_template(template, signal, profile))
        return drafts

    @staticmethod
    def _dedupe_drafts(
        drafts: list[RenderedRecommendation],
    ) -> list[RenderedRecommendation]:
        """Collapse same-title drafts within one pass, keeping first order.

        Several friction signals routinely render the identical title (e.g.
        eleven manual-process signals → eleven Startup Automators); without
        this, one pass persists eleven indistinguishable rows.
        """
        seen: set[str] = set()
        unique: list[RenderedRecommendation] = []
        for draft in drafts:
            key = " ".join(draft.title.strip().lower().split())
            if key in seen:
                continue
            seen.add(key)
            unique.append(draft)
        return unique

    def _rank_recommendations(
        self,
        recs: list[RenderedRecommendation],
        profile: BehaviorProfile,
        feedback_history: list[str],
        weights: Optional[PreferenceWeights] = None,
    ) -> list[RenderedRecommendation]:
        """Order drafts by the composite ranking score plus feedback relevance."""
        weights = weights or PreferenceWeights()
        return self.ranking.rank(
            recs,
            profile,
            feedback_history,
            relevance_adjustment=lambda draft: weights.adjustment_for(
                draft.category, draft.friction_type
            ),
        )

    def _filter_existing(
        self, recs: list[RenderedRecommendation], user_id: str
    ) -> list[RenderedRecommendation]:
        """Drop drafts whose title was already generated (dismissals included)."""
        known = RecommendationRepository(self.session).existing_titles(user_id)
        return [draft for draft in recs if draft.title not in known]

    def _feedback_history(self, user_id: str) -> list[str]:
        """All rating strings recorded on the user's recommendations."""
        statement = (
            select(Feedback.rating)
            .join(Recommendation, Feedback.recommendation_id == Recommendation.id)
            .where(Recommendation.user_id == user_id)
        )
        return [str(rating) for rating in self.session.exec(statement).all()]
