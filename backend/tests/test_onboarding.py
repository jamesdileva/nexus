"""Tests for Sprint 27 onboarding restart (observation reset, data kept)."""

import pytest
from fastapi.testclient import TestClient
from sqlmodel import Session, create_engine

from app.db.connection import get_session
from app.main import app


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


class TestRestartOnboarding:
    def test_restart_resets_state_and_keeps_settings(self, client) -> None:
        client.get("/api/v1/settings")  # creates the default user
        client.put(
            "/api/v1/settings",
            json={"permissions": {"applications": True}, "observation_days": 30},
        )
        complete = client.post("/api/v1/onboarding/complete")
        assert complete.json() == {"onboarding_complete": True}

        response = client.post("/api/v1/onboarding/restart")
        assert response.status_code == 200
        assert response.json() == {"onboarding_complete": False}

        status = client.get("/api/v1/onboarding/status").json()
        assert status["onboarding_complete"] is False
        assert status["observation_days_remaining"] == 30

        settings = client.get("/api/v1/settings").json()
        assert settings["observation_days"] == 30
        assert settings["permissions"] == {"applications": True}

    def test_restart_creates_user_when_missing(self, client) -> None:
        response = client.post("/api/v1/onboarding/restart")
        assert response.status_code == 200
        assert response.json() == {"onboarding_complete": False}


class TestObservationStatus:
    def test_status_reports_wall_clock_progress_and_data_volume(
        self, client
    ) -> None:
        client.post("/api/v1/onboarding/complete")
        client.post(
            "/api/v1/activity/events/",
            json={
                "events": [
                    {
                        "event_type": "app_focus",
                        "application": "code.exe",
                        "duration_ms": 60000,
                    }
                ]
            },
        )
        first = client.get("/api/v1/onboarding/status").json()
        assert first["onboarding_complete"] is True
        assert first["observation_start"] is not None
        assert first["observation_days"] >= 7
        assert first["observation_elapsed_days"] == 0
        assert first["observation_complete"] is False
        assert first["event_count"] == 1
        assert first["distinct_active_days"] == 1
        # A reload (second read) must not reset the clock.
        second = client.get("/api/v1/onboarding/status").json()
        assert second["observation_start"] == first["observation_start"]
        assert second["observation_days_remaining"] == first[
            "observation_days_remaining"
        ]

    def test_status_complete_after_window_elapses(self, client, engine) -> None:
        from datetime import datetime, timedelta, timezone
        from sqlmodel import Session

        from app.api.v1.onboarding import ensure_default_user

        client.post("/api/v1/onboarding/complete")
        with Session(engine) as session:
            user = ensure_default_user(session)
            user.observation_start = datetime.now(timezone.utc).replace(
                tzinfo=None
            ) - timedelta(days=30)
            user.observation_days = 7
            session.add(user)
            session.commit()
        body = client.get("/api/v1/onboarding/status").json()
        assert body["observation_complete"] is True
        assert body["observation_days_remaining"] == 0
        assert body["observation_elapsed_days"] >= 30
