"""Tests for Sprint 4 API CRUD endpoints (all mounted under /api/v1)."""

from datetime import datetime, timedelta, timezone

import pytest
from fastapi.testclient import TestClient
from sqlmodel import Session

from app.db.connection import get_session
from app.main import app
from app.repositories.behavior import BehaviorRepository
from app.repositories.recommendations import RecommendationCreate, RecommendationRepository
from app.db.models import BehaviorProfile, WorkflowPattern
from app.services.analysis.behavior_engine import BehaviorEngineService
from app.services.analysis.friction_detector import RECOMMENDATION_HINTS


def _utcnow() -> datetime:
    return datetime.now(timezone.utc).replace(tzinfo=None)


@pytest.fixture(name="client")
def fixture_client(engine):
    """TestClient wired to the in-memory engine via dependency override."""

    def _override_session():
        with Session(engine) as session:
            yield session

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


def _post_events(client, **overrides):
    event = {
        "event_type": "app_focus",
        "application": "code.exe",
        "duration_ms": 60000,
        **overrides,
    }
    return client.post("/api/v1/activity/events/", json={"events": [event]})


class TestActivityEndpoints:
    def test_submit_events_returns_accepted_count(self, onboarded_client) -> None:
        response = _post_events(onboarded_client)
        assert response.status_code == 200
        assert response.json() == {"accepted": 1, "rejected": 0}

    def test_today_summary_aggregates(self, onboarded_client) -> None:
        _post_events(onboarded_client)
        _post_events(onboarded_client, application="chrome.exe", duration_ms=30000)
        response = onboarded_client.get("/api/v1/activity/today")
        assert response.status_code == 200
        body = response.json()
        assert body["total_duration_ms"] == 90000
        assert body["top_apps"][0]["app"] == "code.exe"

    def test_today_empty_is_graceful(self, onboarded_client) -> None:
        response = onboarded_client.get("/api/v1/activity/today")
        assert response.status_code == 200
        assert response.json() == {"total_duration_ms": 0, "top_apps": []}

    def test_history_returns_daily_and_24_hour_pattern(self, onboarded_client) -> None:
        stamp = _utcnow().replace(hour=13, minute=0)
        _post_events(onboarded_client, timestamp=stamp.isoformat())
        response = onboarded_client.get("/api/v1/activity/history", params={"days": 7})
        assert response.status_code == 200
        body = response.json()
        assert len(body["hourly_pattern"]) == 24
        assert body["hourly_pattern"][13] == 60000
        assert any(day["duration_ms"] == 60000 for day in body["daily_totals"])

    def test_app_breakdown_percentages(self, onboarded_client) -> None:
        _post_events(onboarded_client)
        _post_events(onboarded_client, duration_ms=60000)
        response = onboarded_client.get(
            "/api/v1/activity/app-breakdown", params={"days": 7}
        )
        assert response.status_code == 200
        breakdown = response.json()["breakdown"]
        assert len(breakdown) == 1
        assert breakdown[0]["percentage"] == 100.0

    def test_days_query_validated(self, onboarded_client) -> None:
        assert (
            onboarded_client.get("/api/v1/activity/history", params={"days": 0}).status_code
            == 422
        )


class TestProfileEndpoints:
    def test_profile_empty_before_generation(self, onboarded_client) -> None:
        response = onboarded_client.get("/api/v1/profile")
        assert response.status_code == 200
        body = response.json()
        assert body["interests"] == []
        assert body["friction_score"] == 0.0

    def test_workflows_and_friction_empty(self, onboarded_client) -> None:
        assert onboarded_client.get("/api/v1/profile/workflows").json() == {
            "workflows": []
        }
        assert onboarded_client.get("/api/v1/profile/friction").json() == {
            "friction_points": []
        }

    def test_profile_returns_saved_profile(self, engine, onboarded_client) -> None:
        with Session(engine) as session:
            from app.api.v1.onboarding import ensure_default_user

            user = ensure_default_user(session)
            BehaviorRepository(session).save_profile(
                BehaviorProfile(
                    id="profile-1",
                    user_id=user.id,
                    interests=["Development"],
                    workflows=[],
                    pain_points=[{"type": "excessive_switching"}],
                    friction_score=0.42,
                )
            )
        body = onboarded_client.get("/api/v1/profile").json()
        assert body["interests"] == ["Development"]
        assert body["friction_score"] == pytest.approx(0.42)

    def test_workflows_return_saved_pattern(self, engine, onboarded_client) -> None:
        with Session(engine) as session:
            from app.api.v1.onboarding import ensure_default_user

            user = ensure_default_user(session)
            BehaviorRepository(session).save_workflow(
                WorkflowPattern(
                    id="wf-1",
                    user_id=user.id,
                    name="Morning triage",
                    sequence=["outlook.exe", "chrome.exe"],
                    frequency=6,
                    consistency=0.8,
                    confidence=0.9,
                )
            )
        body = onboarded_client.get("/api/v1/profile/workflows").json()
        assert body["workflows"][0]["name"] == "Morning triage"

    def test_friction_hints_survive_persistence_round_trip(
        self, onboarded_client, engine
    ) -> None:
        # Yesterday 09:00 UTC, not today: build_profile's observation
        # window ends at real now, so same-day morning events are
        # future-dated and silently excluded before 09:00 UTC runs.
        stamp = (_utcnow() - timedelta(days=1)).replace(
            hour=9, minute=0, second=0, microsecond=0
        )
        for index in range(12):
            response = _post_events(
                onboarded_client,
                application=f"app{index:02d}.exe",
                timestamp=(stamp + timedelta(minutes=index)).isoformat(),
            )
            assert response.status_code == 200

        with Session(engine) as session:
            from app.api.v1.onboarding import ensure_default_user

            user = ensure_default_user(session)
            user.observation_start = stamp - timedelta(days=1)
            session.add(user)
            session.commit()
            BehaviorEngineService(session).build_profile(user.id)

        points = onboarded_client.get("/api/v1/profile/friction").json()[
            "friction_points"
        ]
        assert any(point["type"] == "excessive_switching" for point in points)
        for point in points:
            assert point["recommendation_hint"] == RECOMMENDATION_HINTS[point["type"]]


class TestProfileBuildEndpoint:
    def test_build_requires_onboarding(self, client) -> None:
        response = client.post("/api/v1/profile/build")
        assert response.status_code == 404

    def test_build_creates_profile_from_evidence(self, onboarded_client) -> None:
        _post_events(onboarded_client)
        _post_events(onboarded_client, application="chrome.exe", duration_ms=30000)
        response = onboarded_client.post("/api/v1/profile/build")
        assert response.status_code == 200
        body = response.json()
        assert body["friction_score"] == 0.0
        assert body["generated_at"] is not None

        profile = onboarded_client.get("/api/v1/profile").json()
        assert profile["generated_at"] == body["generated_at"]

    def test_build_is_idempotent(self, onboarded_client) -> None:
        _post_events(onboarded_client)
        first = onboarded_client.post("/api/v1/profile/build")
        second = onboarded_client.post("/api/v1/profile/build")
        assert first.status_code == 200
        assert second.status_code == 200


class TestRecommendationEndpoints:
    def _create_recommendation(self, engine, title="Auto-tidy downloads") -> str:
        with Session(engine) as session:
            from app.api.v1.onboarding import ensure_default_user

            user = ensure_default_user(session)
            rec = RecommendationRepository(session).create(
                RecommendationCreate(
                    user_id=user.id,
                    title=title,
                    description="Sort downloads weekly.",
                    category="automation",
                    evidence=["friction:repeated_actions"],
                    confidence=0.8,
                    potential_benefit="2 hours/month",
                )
            )
            return rec.id

    def test_list_empty_then_populated(self, engine, onboarded_client) -> None:
        empty = onboarded_client.get("/api/v1/recommendations")
        assert empty.json()["total_new"] == 0
        rec_id = self._create_recommendation(engine)
        body = onboarded_client.get("/api/v1/recommendations").json()
        assert body["total_new"] == 1
        assert [rec["id"] for rec in body["recommendations"]] == [rec_id]

    def test_get_single_and_404(self, engine, onboarded_client) -> None:
        rec_id = self._create_recommendation(engine)
        found = onboarded_client.get(f"/api/v1/recommendations/{rec_id}")
        assert found.status_code == 200
        missing = onboarded_client.get("/api/v1/recommendations/nope")
        assert missing.status_code == 404

    def test_status_update_flow(self, engine, onboarded_client) -> None:
        rec_id = self._create_recommendation(engine)
        response = onboarded_client.put(
            f"/api/v1/recommendations/{rec_id}/status",
            json={"status": "dismissed", "dismissed_reason": "already handled"},
        )
        assert response.status_code == 200
        assert response.json()["status"] == "dismissed"
        filtered = onboarded_client.get(
            "/api/v1/recommendations", params={"status": "new"}
        ).json()
        assert filtered["recommendations"] == []

    def test_invalid_status_rejected(self, engine, onboarded_client) -> None:
        rec_id = self._create_recommendation(engine)
        response = onboarded_client.put(
            f"/api/v1/recommendations/{rec_id}/status",
            json={"status": "published"},
        )
        assert response.status_code == 422


class TestFeedbackEndpoint:
    def test_feedback_requires_existing_recommendation(
        self, onboarded_client
    ) -> None:
        response = onboarded_client.post(
            "/api/v1/feedback/",
            json={"recommendation_id": "ghost", "rating": "useful"},
        )
        assert response.status_code == 404

    def test_feedback_round_trip(self, engine, onboarded_client) -> None:
        with Session(engine) as session:
            from app.api.v1.onboarding import ensure_default_user

            user = ensure_default_user(session)
            rec = RecommendationRepository(session).create(
                RecommendationCreate(
                    user_id=user.id,
                    title="T",
                    description="D",
                    category="app_idea",
                    evidence=[],
                    confidence=0.5,
                    potential_benefit="1 hour/month",
                )
            )
            rec_id = rec.id
        created = onboarded_client.post(
            "/api/v1/feedback/",
            json={"recommendation_id": rec_id, "rating": "not_useful"},
        )
        assert created.status_code == 200
        assert created.json()["rating"] == "not_useful"
        invalid = onboarded_client.post(
            "/api/v1/feedback/",
            json={"recommendation_id": rec_id, "rating": "meh"},
        )
        assert invalid.status_code == 422


class TestDataOwnershipEndpoints:
    def test_export_contains_all_tables(self, onboarded_client) -> None:
        _post_events(onboarded_client)
        exported = onboarded_client.post("/api/v1/export")
        assert exported.status_code == 200
        body = exported.json()
        for table in (
            "users",
            "activity_events",
            "browser_events",
            "workflow_patterns",
            "behavior_profiles",
            "recommendations",
            "feedback",
        ):
            assert table in body
        assert len(body["activity_events"]) == 1

    def test_delete_all_data_clears_everything(self, onboarded_client) -> None:
        _post_events(onboarded_client)
        response = onboarded_client.delete("/api/v1/data")
        assert response.status_code == 200
        counts = response.json()["counts"]
        assert counts["activity_events"] == 1
        exported = onboarded_client.post("/api/v1/export").json()
        assert all(len(rows) == 0 for rows in exported.values())
