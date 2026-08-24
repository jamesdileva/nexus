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
