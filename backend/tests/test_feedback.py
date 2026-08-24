"""Sprint 26 tests: feedback processing and relevance learning."""

from uuid import uuid4

import pytest
from fastapi.testclient import TestClient
from sqlmodel import Session

from app.api.v1.onboarding import find_default_user
from app.db.connection import get_session
from app.db.models import BehaviorProfile, Recommendation
from app.main import app
from app.repositories.behavior import BehaviorRepository
from app.repositories.feedback import FeedbackCreate
from app.repositories.recommendations import (
    RecommendationCreate,
    RecommendationRepository,
)
from app.services.feedback_service import FeedbackService
from app.services.recommendations.opportunity_engine import OpportunityEngineService
from app.services.recommendations.ranking_service import (
    RankingService,
    WEIGHT_RELEVANCE,
)
from app.services.recommendations.relevance_learner import (
    PreferenceWeights,
    RelevanceLearner,
)
from app.services.recommendations.templates import RenderedRecommendation


def _utcnow():
    from datetime import datetime, timezone

    return datetime.now(timezone.utc).replace(tzinfo=None)


def _profile(user_id: str, pain_points: list[dict]) -> BehaviorProfile:
    """Behavior profile with the given friction signals."""
    return BehaviorProfile(
        id=str(uuid4()),
        user_id=user_id,
        interests=[],
        workflows=[],
        pain_points=pain_points,
        friction_score=0.2,
        profile_data={},
        generated_at=_utcnow(),
        active=True,
    )


def _rec(
    session: Session,
    user_id: str = "u-1",
    title: str = "Rec",
    category: str = "app_idea",
    evidence: list | None = None,
) -> Recommendation:
    """Persist one recommendation for feedback tests."""
    return RecommendationRepository(session).create(
        RecommendationCreate(
            user_id=user_id,
            title=title,
            description="desc",
            category=category,
            evidence=evidence or [],
            confidence=0.6,
            potential_benefit="benefit",
        )
    )


SWITCH_SIGNAL = {
    "type": "excessive_switching",
    "severity": "medium",
    "count": 14,
    "threshold": 10,
    "context": "14 app switches during 2026-08-20 09:00",
}

TAB_SIGNAL = {
    "type": "abandoned_tabs",
    "severity": "high",
    "count": 6,
    "threshold": 48,
    "context": "6 URL(s) unvisited for over 48h",
}


class TestFeedbackService:
    def test_useful_rating_accepts_the_recommendation(self, session: Session) -> None:
        recommendation = _rec(session)
        record = FeedbackService(session).process_feedback(
            FeedbackCreate(
                recommendation_id=recommendation.id, user_id="u-1", rating="useful"
            )
        )
        assert record.rating == "useful"
        stored = RecommendationRepository(session).get(recommendation.id)
        assert stored.status == "accepted"
        assert stored.dismissed_reason is None

    def test_not_useful_rating_dismisses_with_reason(self, session: Session) -> None:
        recommendation = _rec(session)
        FeedbackService(session).process_feedback(
            FeedbackCreate(
                recommendation_id=recommendation.id, user_id="u-1", rating="not_useful"
            )
        )
        stored = RecommendationRepository(session).get(recommendation.id)
        assert stored.status == "dismissed"
        assert stored.dismissed_reason == "feedback:not_useful"

    def test_ignore_rating_dismisses_as_well(self, session: Session) -> None:
        recommendation = _rec(session)
        FeedbackService(session).process_feedback(
            FeedbackCreate(
                recommendation_id=recommendation.id, user_id="u-1", rating="ignore"
            )
        )
        stored = RecommendationRepository(session).get(recommendation.id)
        assert stored.status == "dismissed"
        assert stored.dismissed_reason == "feedback:ignore"

    def test_unknown_recommendation_raises_value_error(self, session: Session) -> None:
        with pytest.raises(ValueError):
            FeedbackService(session).process_feedback(
                FeedbackCreate(recommendation_id="missing", user_id="u-1", rating="useful")
            )

    def test_history_scopes_to_user_and_joins_titles(self, session: Session) -> None:
        mine_useful = _rec(session, title="Tab Manager", category="app_idea")
        mine_ignore = _rec(session, title="Switch Minimizer")
        theirs = _rec(session, user_id="u-2", title="Other User Rec")
        service = FeedbackService(session)
        service.process_feedback(
            FeedbackCreate(recommendation_id=mine_useful.id, user_id="u-1", rating="useful")
        )
        service.process_feedback(
            FeedbackCreate(recommendation_id=mine_ignore.id, user_id="u-1", rating="ignore")
        )
        service.process_feedback(
            FeedbackCreate(recommendation_id=theirs.id, user_id="u-2", rating="useful")
        )
        history = service.get_feedback_history("u-1").entries
        assert {(entry.recommendation_title, entry.rating) for entry in history} == {
            ("Tab Manager", "useful"),
            ("Switch Minimizer", "ignore"),
        }
        assert all(entry.category for entry in history)

    def test_ratings_summary_counts_each_value(self, session: Session) -> None:
        recommendation = _rec(session)
        service = FeedbackService(session)
        for rating in ("useful", "useful", "not_useful"):
            service.process_feedback(
                FeedbackCreate(
                    recommendation_id=recommendation.id, user_id="u-1", rating=rating
                )
            )
        assert service.get_recommendation_ratings(recommendation.id) == {
            "useful": 2,
            "not_useful": 1,
            "ignore": 0,
            "total": 3,
        }


class TestRelevanceLearner:
    def _rated_rec(
        self,
        session: Session,
        rating: str,
        category: str,
        friction_type: str,
        user_id: str = "u-1",
    ) -> None:
        recommendation = _rec(
            session,
            user_id=user_id,
            category=category,
            evidence=[f"{friction_type}: context"],
        )
        FeedbackService(session).process_feedback(
            FeedbackCreate(recommendation_id=recommendation.id, user_id=user_id, rating=rating)
        )

    def test_category_and_friction_scores_average_ratings(self, session: Session) -> None:
        self._rated_rec(session, "useful", "automation", "manual_process")
        self._rated_rec(session, "not_useful", "automation", "manual_process")
        self._rated_rec(session, "useful", "app_idea", "abandoned_tabs")
        weights = RelevanceLearner(session).adjust_user_preferences("u-1")
        assert weights.categories == {"automation": 0.5, "app_idea": 1.0}
        assert weights.friction_types == {"manual_process": 0.5, "abandoned_tabs": 1.0}

    def test_other_users_feedback_is_ignored(self, session: Session) -> None:
        self._rated_rec(session, "not_useful", "app_idea", "abandoned_tabs", user_id="u-2")
        weights = RelevanceLearner(session).adjust_user_preferences("u-1")
        assert weights.categories == {}
        assert weights.friction_types == {}

    def test_ignore_only_history_still_penalizes(self, session: Session) -> None:
        self._rated_rec(session, "ignore", "workflow_improvement", "excessive_switching")
        learner = RelevanceLearner(session)
        assert learner.adjust_user_preferences("u-1").categories[
            "workflow_improvement"
        ] == 0.0
        assert learner._category_feedback_score("workflow_improvement") == 0.0

    def test_private_scores_return_none_without_data(self, session: Session) -> None:
        self._rated_rec(session, "useful", "app_idea", "abandoned_tabs")
        learner = RelevanceLearner(session)
        learner.adjust_user_preferences("u-1")
        assert learner._category_feedback_score("app_idea") == 1.0
        assert learner._friction_type_feedback_score("abandoned_tabs") == 1.0
        assert learner._category_feedback_score("automation") is None
        assert learner._friction_type_feedback_score("manual_process") is None

    def test_adjustment_combines_boost_and_penalty(self) -> None:
        positive = PreferenceWeights(categories={"app_idea": 1.0})
        negative = PreferenceWeights(friction_types={"abandoned_tabs": 0.0})
        assert positive.adjustment_for("app_idea", "abandoned_tabs") == 0.1
        assert negative.adjustment_for("app_idea", "abandoned_tabs") == -0.15
        combined = PreferenceWeights(
            categories={"app_idea": 1.0}, friction_types={"abandoned_tabs": 0.0}
        )
        assert combined.adjustment_for("app_idea", "abandoned_tabs") == -0.05

    def test_adjustment_is_zero_without_data(self) -> None:
        assert PreferenceWeights().adjustment_for("app_idea", "abandoned_tabs") == 0.0


def _draft(category: str, friction_type: str, confidence: float = 0.6) -> RenderedRecommendation:
    """Two otherwise identical drafts differing only by category/friction."""
    return RenderedRecommendation(
        friction_type=friction_type,
        title=f"Draft {category}",
        description="plain text",
        category=category,
        confidence=confidence,
        potential_benefit="b",
        benefit_hours_per_month=0.0,
    )


class TestRankingWithRelevanceAdjustment:
    def test_positive_adjustment_raises_score_by_weighted_amount(self) -> None:
        draft = _draft("app_idea", "abandoned_tabs")
        base = RankingService.score_recommendation(draft, None, [])
        boosted = RankingService.score_recommendation(draft, None, [], 0.1)
        assert round(boosted - base, 3) == round(WEIGHT_RELEVANCE * 0.1, 3)

    def test_negative_penalty_shifts_relevance_toward_zero(self) -> None:
        draft = _draft("app_idea", "abandoned_tabs")
        # conf .6 -> .24, benefit 0, relevance (.5-.15)=.35 -> .07, feedback .5 -> .05
        score = RankingService.score_recommendation(draft, None, [], -0.15)
        assert score == 0.36

    def test_learned_weights_flip_ranking_order(self) -> None:
        favored = _draft("app_idea", "abandoned_tabs")
        unfavored = _draft("workflow_improvement", "excessive_switching")
        weights = PreferenceWeights(categories={"app_idea": 1.0})
        ranked = RankingService.rank(
            [unfavored, favored],
            None,
            [],
            relevance_adjustment=lambda d: weights.adjustment_for(
                d.category, d.friction_type
            ),
        )
        assert [draft.category for draft in ranked] == ["app_idea", "workflow_improvement"]

    def test_engine_applies_learned_weights(self, session: Session) -> None:
        BehaviorRepository(session).save_profile(_profile("u-1", [TAB_SIGNAL]))
        engine_service = OpportunityEngineService(session)
        (created,) = engine_service.generate_recommendations("u-1")
        FeedbackService(session).process_feedback(
            FeedbackCreate(recommendation_id=created.id, user_id="u-1", rating="useful")
        )
        profile = BehaviorRepository(session).get_latest_profile("u-1")
        favored = _draft("app_idea", "abandoned_tabs")
        neutral = _draft("workflow_improvement", "repeated_actions")
        weights = engine_service.learner.adjust_user_preferences("u-1")
        ranked = engine_service._rank_recommendations(
            [neutral, favored], profile, [], weights
        )
        assert ranked[0].category == "app_idea"


@pytest.fixture(name="client")
def fixture_client(engine):
    """TestClient wired to the in-memory engine via dependency override."""

    def _override_session():
        with Session(engine) as override_session:
            yield override_session

    app.dependency_overrides[get_session] = _override_session
    client = TestClient(app)
    yield client
    app.dependency_overrides.clear()


@pytest.fixture(name="onboarded_client")
def fixture_onboarded_client(client):
    """Client whose default user has completed onboarding."""
    response = client.post("/api/v1/onboarding/complete")
    assert response.status_code == 200
    return client


class TestFeedbackAPI:
    def _seed_two_recommendations(self, onboarded_client, engine) -> dict[str, dict]:
        with Session(engine) as request_session:
            user = find_default_user(request_session)
            BehaviorRepository(request_session).save_profile(
                _profile(user.id, [SWITCH_SIGNAL, TAB_SIGNAL])
            )
        response = onboarded_client.post("/api/v1/recommendations/generate")
        assert response.status_code == 200
        return {rec["title"]: rec for rec in response.json()["recommendations"]}

    def test_submit_then_read_history_and_status(
        self, onboarded_client, engine
    ) -> None:
        by_title = self._seed_two_recommendations(onboarded_client, engine)
        tab_rec = next(
            body for title, body in by_title.items() if "Tab Manager" in title
        )
        created = onboarded_client.post(
            "/api/v1/feedback/",
            json={"recommendation_id": tab_rec["id"], "rating": "useful"},
        )
        assert created.status_code == 200
        assert created.json()["rating"] == "useful"

        history = onboarded_client.get("/api/v1/feedback/history")
        assert history.status_code == 200
        entries = history.json()["entries"]
        assert len(entries) == 1
        assert entries[0]["recommendation_title"] == tab_rec["title"]
        assert entries[0]["category"] == "app_idea"

        listing = onboarded_client.get("/api/v1/recommendations").json()
        statuses = {rec["id"]: rec["status"] for rec in listing["recommendations"]}
        assert statuses[tab_rec["id"]] == "accepted"

    def test_not_useful_dismisses_via_api(self, onboarded_client, engine) -> None:
        by_title = self._seed_two_recommendations(onboarded_client, engine)
        switch_rec = next(
            body for title, body in by_title.items() if "Context Switch" in title
        )
        response = onboarded_client.post(
            "/api/v1/feedback/",
            json={"recommendation_id": switch_rec["id"], "rating": "not_useful"},
        )
        assert response.status_code == 200
        listing = onboarded_client.get("/api/v1/recommendations").json()
        target = next(
            rec for rec in listing["recommendations"] if rec["id"] == switch_rec["id"]
        )
        assert target["status"] == "dismissed"
        assert target["dismissed_reason"] == "feedback:not_useful"

    def test_unknown_recommendation_returns_404(self, onboarded_client) -> None:
        response = onboarded_client.post(
            "/api/v1/feedback/",
            json={"recommendation_id": str(uuid4()), "rating": "useful"},
        )
        assert response.status_code == 404

    def test_invalid_rating_rejected(self, onboarded_client, engine) -> None:
        by_title = self._seed_two_recommendations(onboarded_client, engine)
        some_rec = next(iter(by_title.values()))
        response = onboarded_client.post(
            "/api/v1/feedback/",
            json={"recommendation_id": some_rec["id"], "rating": "meh"},
        )
        assert response.status_code == 422
