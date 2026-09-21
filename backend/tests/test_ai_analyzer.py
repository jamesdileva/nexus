"""Sprint 21 tests: AIAnalysisService insight generation and insights API."""

from __future__ import annotations

import json
from datetime import datetime, timedelta, timezone
from typing import Any, Optional
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient
from pydantic import ValidationError
from sqlmodel import Session, select

from app.api.v1.onboarding import find_default_user
from app.core.ai_config import AIConfig
from app.db.connection import get_session
from app.db.models import ActivityEvent, BehaviorProfile
from app.main import app
from app.repositories.insights import InsightCreate, InsightRepository
from app.services.ai.ollama_client import DEFAULT_SYSTEM_PROMPT
from app.services.analysis.ai_analyzer import (
    AIDisabledError,
    AIAnalysisService,
    AIUnavailableError,
    InsightDraft,
    NoBehaviorProfileError,
)

ANCHOR = datetime(2026, 8, 21)  # fixed naive-UTC moment for deterministic tests

SIGNAL = {
    "type": "excessive_switching",
    "severity": "medium",
    "count": 13,
    "threshold": 10,
    "context": "13 app switches during 2026-08-21 09:00",
    "recommendation_hint": "Batch similar tasks (Context Switch Minimizer)",
}

LLM_RESPONSE = json.dumps(
    {
        "insights": [
            {
                "title": "Fragmented mornings",
                "description": "Frequent app switching during morning hours breaks focus.",
                "category": "workflow_improvement",
                "evidence": ["excessive_switching", "Development"],
            },
            {
                "title": "Local note capture app",
                "description": "Heavy editor use suggests demand for a scratchpad tool.",
                "category": "app_idea",
                "evidence": ["Development"],
            },
        ],
        "recommendations": [],
    }
)


def _utcnow() -> datetime:
    return datetime.now(timezone.utc).replace(tzinfo=None)


def _event(
    user_id: str, application: str, hours: float = 1.0, recent: bool = False
) -> ActivityEvent:
    return ActivityEvent(
        id=str(uuid4()),
        user_id=user_id,
        event_type="app_focus",
        application=application,
        duration_ms=int(hours * 3_600_000),
        # Window-dependent assertions (30-day summary) need events near now;
        # ANCHOR keeps the rest deterministic.
        timestamp=_utcnow() if recent else ANCHOR,
    )


def _profile(
    user_id: str,
    interests: list[str] | None = None,
    workflows: list[str] | None = None,
    pain_points: list[dict] | None = None,
) -> BehaviorProfile:
    return BehaviorProfile(
        id=str(uuid4()),
        user_id=user_id,
        interests=interests if interests is not None else ["Development"],
        workflows=workflows or [],
        pain_points=pain_points if pain_points is not None else [SIGNAL],
        friction_score=0.15,
        profile_data={
            "event_count": 12,
            "browser_visit_count": 4,
            "interest_confidence": {"Development": 0.42},
        },
    )


def _seed_profile(current_session: Session, profile: BehaviorProfile) -> None:
    current_session.add(profile)
    current_session.commit()


def _only_profile_id(current_session: Session) -> str:
    rows = current_session.exec(select(BehaviorProfile)).all()
    assert len(rows) == 1
    return rows[0].id


class FakeOllamaClient:
    """Deterministic stand-in for OllamaClient recording every call."""

    def __init__(
        self,
        response: str = LLM_RESPONSE,
        available: bool = True,
    ) -> None:
        self.config = AIConfig(enabled=True)
        self.response = response
        self.available_flag = available
        self.calls: list[dict[str, Any]] = []

    def is_available(self) -> bool:
        return self.available_flag

    def generate(self, prompt: str, system_prompt: Optional[str] = None) -> str:
        self.calls.append({"prompt": prompt, "system_prompt": system_prompt})
        return self.response


class TestBuildBehaviorSummary:
    def test_summary_contains_aggregates_only(self, session: Session) -> None:
        session.add_all(
            [
                _event("u-1", "code.exe", 8.0, recent=True),
                _event("u-1", "slack.exe", 2.0, recent=True),
            ]
        )
        _seed_profile(session, _profile("u-1"))
        profile = session.get(BehaviorProfile, _only_profile_id(session))

        summary = AIAnalysisService(session)._build_behavior_summary(profile)

        assert summary["top_applications"] == [
            {"application": "code.exe", "hours": 8.0, "category": "Development"},
            {"application": "slack.exe", "hours": 2.0, "category": "Communication"},
        ]
        assert summary["friction_signals"] == [
            {
                "type": "excessive_switching",
                "severity": "medium",
                "count": 13,
                "threshold": 10,
                "context": SIGNAL["context"],
                "recommendation_hint": SIGNAL["recommendation_hint"],
            }
        ]
        assert summary["interests"] == [{"name": "Development", "confidence": 0.42}]
        assert summary["observation"] == {
            "event_count": 12,
            "browser_visit_count": 4,
            "friction_score": 0.15,
        }

    def test_summary_trims_workflows_to_prompt_budget(self, session: Session) -> None:
        from app.db.models import WorkflowPattern

        ids: list[str] = []
        for index in range(10):
            pattern = WorkflowPattern(
                id=str(uuid4()),
                user_id="u-1",
                name=f"flow-{index:02d}",
                sequence=[f"app{n}.exe" for n in range(12)],
                frequency=index + 1,
                consistency=0.9,
                confidence=index / 10,
            )
            session.add(pattern)
            ids.append(pattern.id)
        session.commit()
        _seed_profile(session, _profile("u-1", workflows=ids))
        profile = session.get(BehaviorProfile, _only_profile_id(session))

        summary = AIAnalysisService(session)._build_behavior_summary(profile)

        assert len(summary["workflows"]) == 8
        # Highest confidence first.
        assert summary["workflows"][0]["name"] == "flow-09"
        assert all(
            len(item["sequence"]) <= 6 for item in summary["workflows"]
        )

    def test_summary_prompt_demands_json_only(self) -> None:
        prompt = AIAnalysisService.build_summary_prompt({"observation": {}})
        assert "ONLY a JSON object" in prompt
        assert '"insights"' in prompt
        assert "app_idea|automation|workflow_improvement" in prompt

    def test_summary_is_json_serializable_without_raw_data(
        self, session: Session
    ) -> None:
        raw_visit = _event("u-1", "chrome.exe")
        raw_visit.url = "https://secret.example.com/private-page"
        raw_visit.window_title = "Private Document Title"
        raw_visit.file_path = "C:/Users/j/secret.txt"
        session.add(raw_visit)
        _seed_profile(session, _profile("u-1"))
        profile = session.get(BehaviorProfile, _only_profile_id(session))

        summary = AIAnalysisService(session)._build_behavior_summary(profile)

        serialized = json.dumps(summary)
        assert "url" not in summary
        assert "window_title" not in summary
        assert "file_path" not in summary
        assert "secret" not in serialized

    def test_empty_profile_yields_empty_structured_lists(self, session: Session) -> None:
        _seed_profile(session, _profile("u-empty", interests=[], pain_points=[]))
        profile = session.get(BehaviorProfile, _only_profile_id(session))
        summary = AIAnalysisService(session)._build_behavior_summary(profile)
        assert summary["top_applications"] == []
        assert summary["workflows"] == []
        assert summary["friction_signals"] == []
        assert summary["interests"] == []


class TestParseInsights:
    def test_parses_plain_json_response(self, session: Session) -> None:
        drafts = AIAnalysisService(session)._parse_insights(LLM_RESPONSE)
        assert [draft.title for draft in drafts] == [
            "Fragmented mornings",
            "Local note capture app",
        ]
        assert drafts[0].category == "workflow_improvement"
        assert drafts[0].evidence == ["excessive_switching", "Development"]

    def test_parses_markdown_fenced_json(self, session: Session) -> None:
        fenced = f"```json\n{LLM_RESPONSE}\n```"
        assert len(AIAnalysisService(session)._parse_insights(fenced)) == 2

    def test_skips_invalid_entries(self, session: Session) -> None:
        response = json.dumps(
            {
                "insights": [
                    {"title": "", "description": "x", "category": "app_idea"},
                    {"title": "No category", "description": "x"},
                    {"title": "Bad category", "description": "x", "category": "poem"},
                    "not-an-object",
                    {"title": "Valid", "description": "y", "category": "automation"},
                ]
            }
        )
        drafts = AIAnalysisService(session)._parse_insights(response)
        assert [draft.title for draft in drafts] == ["Valid"]
        assert drafts[0].category == "automation"

    def test_garbage_response_returns_empty_list(self, session: Session) -> None:
        assert AIAnalysisService(session)._parse_insights("rambling prose") == []
        assert AIAnalysisService(session)._parse_insights('{"insights": "nope"}') == []
        assert AIAnalysisService(session)._parse_insights("{}") == []


class TestInsightDraftModel:
    def test_rejects_unknown_category(self) -> None:
        with pytest.raises(ValidationError):
            InsightDraft(title="t", description="d", category="code_generator")

    def test_evidence_defaults_to_empty_list(self) -> None:
        draft = InsightDraft(title="t", description="d", category="automation")
        assert draft.evidence == []


class TestSystemPrompt:
    def test_service_uses_guide_system_prompt(self, session: Session) -> None:
        assert AIAnalysisService(session)._build_system_prompt() == DEFAULT_SYSTEM_PROMPT


class TestGenerateInsights:
    def test_happy_path_persists_and_returns_insights(self, session: Session) -> None:
        session.add_all([_event("u-1", "code.exe", 8.0, recent=True)])
        _seed_profile(session, _profile("u-1"))
        fake = FakeOllamaClient()

        insights = AIAnalysisService(
            session, config=AIConfig(enabled=True), client=fake
        ).generate_insights("u-1")

        assert len(insights) == 2
        assert insights[0].title == "Fragmented mornings"
        assert insights[0].evidence_ref == ["excessive_switching", "Development"]

        stored = InsightRepository(session).get_multi("u-1")
        assert sorted(row.title for row in stored) == [
            "Fragmented mornings",
            "Local note capture app",
        ]

        call = fake.calls[0]
        assert call["system_prompt"] == DEFAULT_SYSTEM_PROMPT
        assert "excessive_switching" in call["prompt"]
        assert "Development" in call["prompt"]
        assert '"code.exe"' in call["prompt"]

    def test_disabled_config_raises_before_any_call(self, session: Session) -> None:
        fake = FakeOllamaClient()
        service = AIAnalysisService(
            session, config=AIConfig(enabled=False), client=fake
        )
        with pytest.raises(AIDisabledError):
            service.generate_insights("u-1")
        assert fake.calls == []

    def test_unavailable_llm_raises(self, session: Session) -> None:
        _seed_profile(session, _profile("u-1"))
        fake = FakeOllamaClient(available=False)
        with pytest.raises(AIUnavailableError):
            AIAnalysisService(
                session, config=AIConfig(enabled=True), client=fake
            ).generate_insights("u-1")
        assert fake.calls == []

    def test_missing_profile_raises(self, session: Session) -> None:
        fake = FakeOllamaClient()
        with pytest.raises(NoBehaviorProfileError):
            AIAnalysisService(
                session, config=AIConfig(enabled=True), client=fake
            ).generate_insights("u-none")
        assert fake.calls == []

    def test_rerun_on_unchanged_data_stores_nothing_new(
        self, session: Session
    ) -> None:
        session.add_all([_event("u-1", "code.exe", 8.0)])
        _seed_profile(session, _profile("u-1"))
        fake = FakeOllamaClient()
        service = AIAnalysisService(
            session, config=AIConfig(enabled=True), client=fake
        )
        assert len(service.generate_insights("u-1")) == 2
        assert service.generate_insights("u-1") == []
        assert len(InsightRepository(session).get_multi("u-1")) == 2

    def test_within_run_title_dupes_collapse(self, session: Session) -> None:
        session.add_all([_event("u-1", "code.exe", 8.0)])
        _seed_profile(session, _profile("u-1"))
        dupe_response = json.dumps(
            {
                "insights": [
                    {
                        "title": "Fragmented mornings",
                        "description": "First wording.",
                        "category": "workflow_improvement",
                        "evidence": ["excessive_switching"],
                    },
                    {
                        "title": "  fragmented MORNINGS ",
                        "description": "Second wording.",
                        "category": "automation",
                        "evidence": ["excessive_switching"],
                    },
                ],
                "recommendations": [],
            }
        )
        fake = FakeOllamaClient(response=dupe_response)
        created = AIAnalysisService(
            session, config=AIConfig(enabled=True), client=fake
        ).generate_insights("u-1")
        assert [row.title for row in created] == ["Fragmented mornings"]
        assert len(InsightRepository(session).get_multi("u-1")) == 1

    def test_malformed_llm_output_stores_nothing(self, session: Session) -> None:
        _seed_profile(session, _profile("u-1"))
        fake = FakeOllamaClient(response="prose only, no JSON")
        service = AIAnalysisService(
            session, config=AIConfig(enabled=True), client=fake
        )
        assert service.generate_insights("u-1") == []
        assert InsightRepository(session).get_multi("u-1") == []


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


class TestInsightsAPI:
    def test_get_returns_stored_insights_newest_first(
        self, onboarded_client, engine
    ) -> None:
        with Session(engine) as request_session:
            user = find_default_user(request_session)
            moment = _utcnow()
            repo = InsightRepository(request_session)
            repo.create(
                InsightCreate(
                    user_id=user.id,
                    title="Older insight",
                    description="first",
                    category="automation",
                    evidence_ref=["repeated_actions"],
                    created_at=moment - timedelta(minutes=5),
                )
            )
            repo.create(
                InsightCreate(
                    user_id=user.id,
                    title="Newer insight",
                    description="second",
                    category="app_idea",
                    evidence_ref=[],
                    created_at=moment,
                )
            )

        response = onboarded_client.get("/api/v1/analysis/insights")
        assert response.status_code == 200
        body = response.json()
        assert [item["title"] for item in body["insights"]] == [
            "Newer insight",
            "Older insight",
        ]
        assert body["total"] == 2

    def test_generate_returns_503_when_disabled(self, onboarded_client) -> None:
        response = onboarded_client.post("/api/v1/analysis/generate")
        assert response.status_code == 503
        assert "disabled" in response.json()["detail"].lower()

    def test_generate_builds_missing_profile_instead_of_409(
        self, onboarded_client, engine, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        monkeypatch.setenv("NEXUS_AI_ENABLED", "true")
        from app.services.ai.ollama_client import OllamaClient
        from app.repositories.behavior import BehaviorRepository

        monkeypatch.setattr(
            OllamaClient,
            "_request_json",
            staticmethod(lambda method, path, payload: {"models": [{"name": "llama3"}]}),
        )
        response = onboarded_client.post("/api/v1/analysis/generate")
        # Empty evidence builds an empty profile; the stubbed LLM returns no
        # parseable insights, so the pass succeeds with zero generated.
        assert response.status_code == 200
        assert response.json()["generated"] == 0
        with Session(engine) as request_session:
            user = find_default_user(request_session)
            assert (
                BehaviorRepository(request_session).get_latest_profile(user.id)
                is not None
            )

    def test_generate_end_to_end_with_stubbed_transport(
        self, onboarded_client, engine, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        from app.services.ai.ollama_client import OllamaClient

        monkeypatch.setenv("NEXUS_AI_ENABLED", "true")

        with Session(engine) as request_session:
            user = find_default_user(request_session)
            _seed_profile(request_session, _profile(user.id))

        responses = iter(
            [
                {"models": [{"name": "llama3"}]},
                {"response": LLM_RESPONSE},
            ]
        )
        monkeypatch.setattr(
            OllamaClient,
            "_request_json",
            staticmethod(lambda method, path, payload: next(responses)),
        )
        response = onboarded_client.post("/api/v1/analysis/generate")
        assert response.status_code == 200
        body = response.json()
        assert body["generated"] == 2
        assert body["insights"][0]["title"] == "Fragmented mornings"

        listing = onboarded_client.get("/api/v1/analysis/insights")
        assert listing.status_code == 200
        assert listing.json()["total"] == 2

    def test_generate_maps_llm_failure_to_502(
        self, onboarded_client, engine, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        import urllib.error

        from app.services.ai.ollama_client import OllamaClient

        monkeypatch.setenv("NEXUS_AI_ENABLED", "true")

        with Session(engine) as request_session:
            user = find_default_user(request_session)
            _seed_profile(request_session, _profile(user.id))

        def flaky_transport(method: str, path: str, payload: dict):
            if path == "/api/tags":
                return {"models": [{"name": "llama3"}]}
            raise urllib.error.URLError("boom")

        monkeypatch.setattr(
            OllamaClient, "_request_json", staticmethod(flaky_transport)
        )
        response = onboarded_client.post("/api/v1/analysis/generate")
        assert response.status_code == 502
