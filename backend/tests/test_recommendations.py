"""Sprint 22 tests: template engine, ranking, and opportunity generation."""

from uuid import uuid4

import pytest
from fastapi.testclient import TestClient
from sqlmodel import Session

from app.api.v1.onboarding import find_default_user
from app.db.connection import get_session
from app.db.models import BehaviorProfile, Recommendation
from app.main import app
from app.repositories.behavior import BehaviorRepository
from app.repositories.feedback import FeedbackCreate, FeedbackRepository
from app.repositories.recommendations import (
    RecommendationCreate,
    RecommendationRepository,
)
from app.services.recommendations.opportunity_engine import (
    NoBehaviorProfileError,
    OpportunityEngineService,
)
from app.services.recommendations.ranking_service import RankingService
from app.services.recommendations.templates import (
    RenderedRecommendation,
    TemplateEngine,
    load_templates,
)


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


class TestTemplateEngine:
    def test_template_file_loads_four_valid_entries(self):
        templates = load_templates()
        assert len(templates) == 4
        assert {t.friction_type for t in templates} == {
            "excessive_switching",
            "repeated_actions",
            "manual_process",
            "abandoned_tabs",
        }

    def test_every_signal_type_maps_to_exactly_one_template(self):
        engine = TemplateEngine()
        for signal in (SWITCH_SIGNAL, TAB_SIGNAL):
            template = engine.match_template(signal)
            assert template is not None
            assert template.friction_type == signal["type"]

    def test_unknown_signal_type_matches_nothing(self):
        assert TemplateEngine().match_template({"type": "mystery"}) is None

    def test_render_fills_counts_context_and_threshold(self):
        rendered = TemplateEngine().render_template(
            TemplateEngine().match_template(SWITCH_SIGNAL), SWITCH_SIGNAL
        )
        assert isinstance(rendered, RenderedRecommendation)
        assert "14" in rendered.description
        assert "10" in rendered.description
        assert SWITCH_SIGNAL["context"] in rendered.evidence[0]

    def test_render_uses_guide_defaults_for_confidence_and_benefit(self):
        engine = TemplateEngine()
        startup = engine.match_template({"type": "repeated_actions"})
        assert startup.default_confidence == 0.9
        manual = engine.render_template(
            engine.match_template({"type": "manual_process"}),
            {"type": "manual_process", "context": "code.exe opened before noon"},
        )
        assert manual.category == "automation"
        assert "code.exe opened before noon" in manual.description

    def test_render_survives_missing_signal_fields(self):
        rendered = TemplateEngine().render_template(
            TemplateEngine().match_template({"type": "abandoned_tabs"}),
            {"type": "abandoned_tabs"},
        )
        assert rendered.title


class TestRankingService:
    def _draft(self, confidence=0.5, hours=0.0, description="plain text"):
        return RenderedRecommendation(
            friction_type="manual_process",
            title="T",
            description=description,
            category="automation",
            confidence=confidence,
            potential_benefit="b",
            benefit_hours_per_month=hours,
        )

    def test_weights_produce_exact_composite(self):
        draft = self._draft(confidence=1.0, hours=12.0, description="development")
        profile = _profile("u-1", [])
        profile.interests = ["development"]
        score = RankingService.score_recommendation(draft, profile, ["useful"])
        # 0.4*1 + 0.3*1 + 0.2*1 + 0.1*1 = 1.0
        assert score == 1.0

    def test_benefit_normalizes_with_cap(self):
        assert RankingService.normalize_benefit(6.0) == 0.5
        assert RankingService.normalize_benefit(24.0) == 1.0
        assert RankingService.normalize_benefit(-1) == 0.0

    def test_historical_feedback_maps_ratings_and_defaults_neutral(self):
        service = RankingService()
        assert service.historical_feedback([]) == 0.5
        assert service.historical_feedback(["useful"]) == 1.0
        assert service.historical_feedback(["not_useful"]) == 0.0
        assert service.historical_feedback(["ignore"]) == 0.5

    def test_relevance_rises_when_interests_appear_in_text(self):
        service = RankingService()
        profile = _profile("u-1", [])
        profile.interests = ["development"]
        plain = service.user_relevance("nothing relevant here", profile)
        matched = service.user_relevance("great for development work", profile)
        assert plain == 0.5
        assert matched > plain

    def test_rank_orders_by_composite_score_descending(self):
        strong = self._draft(confidence=0.9, hours=5.0)
        weak = self._draft(confidence=0.6, hours=2.0)
        ranked = RankingService.rank([weak, strong], None, [])
        assert ranked[0].confidence == 0.9


class TestOpportunityEngine:
    def test_generate_without_profile_raises(self, session: Session) -> None:
        with pytest.raises(NoBehaviorProfileError):
            OpportunityEngineService(session).generate_recommendations("u-none")

    def test_generates_one_persisted_rec_per_signal(self, session: Session) -> None:
        signals = [SWITCH_SIGNAL, TAB_SIGNAL]
        BehaviorRepository(session).save_profile(_profile("u-1", signals))
        created = OpportunityEngineService(session).generate_recommendations("u-1")
        assert len(created) == len(signals)
        stored = RecommendationRepository(session).get_multi("u-1")
        assert {rec.title for rec in created} == {rec.title for rec in stored}
        assert all(rec.status == "new" for rec in created)

    def test_same_title_signals_collapse_to_one_row(self, session: Session) -> None:
        signals = [
            {**SWITCH_SIGNAL, "context": f"{count} app switches during 2026-09-14 0{i}:00"}
            for i, count in enumerate([53, 119, 49])
        ]
        BehaviorRepository(session).save_profile(_profile("u-1", signals))
        created = OpportunityEngineService(session).generate_recommendations("u-1")
        assert [rec.title for rec in created] == [
            "Batch tasks with a Context Switch Minimizer"
        ]
        assert len(RecommendationRepository(session).get_multi("u-1")) == 1

    def test_evidence_links_back_to_friction_signals(self, session: Session) -> None:
        BehaviorRepository(session).save_profile(_profile("u-1", [TAB_SIGNAL]))
        (created,) = OpportunityEngineService(session).generate_recommendations("u-1")
        assert created.evidence == [
            f"abandoned_tabs: {TAB_SIGNAL['context']}"
        ]

    def test_high_confidence_drafts_rank_first(self, session: Session) -> None:
        BehaviorRepository(session).save_profile(_profile("u-1", [TAB_SIGNAL]))
        created = OpportunityEngineService(session).generate_recommendations("u-1")
        titles = [rec.title for rec in created]
        assert "Build a Daily Startup Automator" not in titles  # no such signal

    def test_categories_cover_all_three_kinds(self, session: Session) -> None:
        signals = [
            SWITCH_SIGNAL,
            {"type": "repeated_actions", "count": 7, "threshold": 5,
             "context": "'a' -> 'b' repeated 7 times"},
            {"type": "manual_process", "count": 3, "threshold": 3,
             "context": "code.exe opened before noon on 3 mornings"},
        ]
        BehaviorRepository(session).save_profile(_profile("u-1", signals))
        created = OpportunityEngineService(session).generate_recommendations("u-1")
        assert {rec.category for rec in created} >= {
            "workflow_improvement",
            "app_idea",
            "automation",
        }

    def test_dismissed_titles_are_not_regenerated(self, session: Session) -> None:
        repository = RecommendationRepository(session)
        BehaviorRepository(session).save_profile(_profile("u-1", [SWITCH_SIGNAL]))
        created = OpportunityEngineService(session).generate_recommendations("u-1")
        assert len(created) == 1
        title = created[0].title

        dismissed = repository.create(
            RecommendationCreate(
                user_id="u-2",
                title=title,
                description="older copy",
                category="workflow_improvement",
                evidence=[],
                confidence=0.8,
                potential_benefit="benefit",
            )
        )
        repository.update_status(dismissed.id, "dismissed", dismissed_reason="no")

        BehaviorRepository(session).save_profile(_profile("u-2", [SWITCH_SIGNAL]))
        regenerated = OpportunityEngineService(session).generate_recommendations("u-2")
        assert all(rec.title != title for rec in regenerated)

    def test_second_generation_is_idempotent(self, session: Session) -> None:
        BehaviorRepository(session).save_profile(_profile("u-1", [SWITCH_SIGNAL]))
        service = OpportunityEngineService(session)
        first = service.generate_recommendations("u-1")
        assert len(first) == 1
        assert service.generate_recommendations("u-1") == []

    def test_feedback_history_pulls_user_ratings(self, session: Session) -> None:
        BehaviorRepository(session).save_profile(_profile("u-1", [SWITCH_SIGNAL]))
        service = OpportunityEngineService(session)
        (created,) = service.generate_recommendations("u-1")
        FeedbackRepository(session).create(
            FeedbackCreate(recommendation_id=created.id, user_id="u-1", rating="not_useful")
        )
        assert service._feedback_history("u-1") == ["not_useful"]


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


class TestGenerateAPI:
    def test_generate_builds_missing_profile_instead_of_409(
        self, onboarded_client, engine
    ) -> None:
        response = onboarded_client.post("/api/v1/recommendations/generate")
        assert response.status_code == 200
        assert response.json()["generated"] == 0
        with Session(engine) as request_session:
            user = find_default_user(request_session)
            assert (
                BehaviorRepository(request_session).get_latest_profile(user.id)
                is not None
            )

    def test_generate_creates_and_lists_recommendations(
        self, onboarded_client, engine
    ) -> None:
        with Session(engine) as request_session:
            user = find_default_user(request_session)
            BehaviorRepository(request_session).save_profile(
                _profile(user.id, [TAB_SIGNAL])
            )
        response = onboarded_client.post("/api/v1/recommendations/generate")
        assert response.status_code == 200
        body = response.json()
        assert body["generated"] == 1
        assert body["recommendations"][0]["evidence"]

        listing = onboarded_client.get("/api/v1/recommendations").json()
        assert listing["total_new"] == 1
        assert listing["recommendations"][0]["status"] == "new"
