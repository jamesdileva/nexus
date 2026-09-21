"""Tests for Sprint 12 settings endpoints and the legacy-schema migration."""

from datetime import datetime, timedelta, timezone

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import inspect
from sqlmodel import Session, create_engine, select

from app.db import connection as db_connection
from app.db.connection import get_session
from app.db.models import User
from app.main import app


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


class TestSettingsEndpoints:
    def test_get_returns_defaults_and_creates_user(self, client) -> None:
        response = client.get("/api/v1/settings")
        assert response.status_code == 200
        assert response.json() == {
            "permissions": {},
            "observation_days": 14,
            "ai_enabled": False,
            "ai_model": "qwen2.5:7b-instruct",
        }

    def test_put_persists_across_calls(self, client) -> None:
        response = client.put(
            "/api/v1/settings",
            json={
                "permissions": {"applications": True, "browser": False},
                "observation_days": 30,
                "ai_enabled": True,
                "ai_model": "qwen2.5:7b-instruct",
            },
        )
        assert response.status_code == 200
        assert response.json() == {
            "permissions": {"applications": True, "browser": False},
            "observation_days": 30,
            "ai_enabled": True,
            "ai_model": "qwen2.5:7b-instruct",
        }

        refetched = client.get("/api/v1/settings")
        assert refetched.json() == response.json()

    def test_put_partial_update_keeps_other_fields(self, client) -> None:
        client.put(
            "/api/v1/settings",
            json={"permissions": {"files": True}, "observation_days": 7},
        )

        response = client.put("/api/v1/settings", json={"ai_enabled": True})
        assert response.status_code == 200
        body = response.json()
        assert body["permissions"] == {"files": True}
        assert body["observation_days"] == 7
        assert body["ai_enabled"] is True
        assert body["ai_model"] == "qwen2.5:7b-instruct"

    def test_put_rejects_blank_and_oversized_model_names(self, client) -> None:
        assert (
            client.put("/api/v1/settings", json={"ai_model": ""}).status_code
            == 422
        )
        assert (
            client.put(
                "/api/v1/settings", json={"ai_model": "x" * 101}
            ).status_code
            == 422
        )

    def test_put_rejects_unknown_permission_key(self, client) -> None:
        response = client.put(
            "/api/v1/settings",
            json={"permissions": {"camera": True}},
        )
        assert response.status_code == 422
        assert "camera" in response.json()["detail"]

    @pytest.mark.parametrize("days", [0, -7, 6, 31, 365])
    def test_put_rejects_observation_days_out_of_range(self, client, days) -> None:
        response = client.put(
            "/api/v1/settings",
            json={"observation_days": days},
        )
        assert response.status_code == 422

    @pytest.mark.parametrize("days", [7, 30])
    def test_put_accepts_observation_days_bounds(self, client, days) -> None:
        response = client.put("/api/v1/settings", json={"observation_days": days})
        assert response.status_code == 200
        assert response.json()["observation_days"] == days


class TestReadSideClamp:
    """GET /settings must never surface observation_days outside 7-30 (rule 4)."""

    @pytest.mark.parametrize(
        ("stored", "expected"),
        [(0, 7), (-5, 7), (1, 7), (45, 30), (365, 30)],
    )
    def test_get_clamps_out_of_range_observation_days(
        self, engine, client, stored, expected
    ) -> None:
        client.put("/api/v1/settings", json={"observation_days": 14})
        with Session(engine) as session:
            user = session.exec(select(User)).first()
            user.observation_days = stored
            session.add(user)
            session.commit()

        response = client.get("/api/v1/settings")
        assert response.status_code == 200
        assert response.json()["observation_days"] == expected

    def test_get_keeps_in_range_observation_days(self, client) -> None:
        client.put("/api/v1/settings", json={"observation_days": 21})

        response = client.get("/api/v1/settings")
        assert response.json()["observation_days"] == 21


class TestObservationWindow:
    def test_status_uses_configured_observation_days(self, client) -> None:
        updated = client.put("/api/v1/settings", json={"observation_days": 7})
        assert updated.json()["observation_days"] == 7

        completed = client.post("/api/v1/onboarding/complete")
        assert completed.status_code == 200

        status = client.get("/api/v1/onboarding/status")
        body = status.json()
        assert body["onboarding_complete"] is True
        assert body["observation_days_remaining"] == 7
        assert body["observation_days"] == 7
        assert body["observation_complete"] is False

    def test_remaining_counts_down_from_configured_period(self, engine, client) -> None:
        client.put(
            "/api/v1/settings",
            json={"permissions": {"applications": True}, "observation_days": 30},
        )
        client.post("/api/v1/onboarding/complete")

        with Session(engine) as session:
            user = session.exec(select(User)).first()
            user.observation_start = _utcnow() - timedelta(days=3)
            session.add(user)
            session.commit()

        status = client.get("/api/v1/onboarding/status")
        assert status.json()["observation_days_remaining"] == 27


class TestLegacySchemaMigration:
    def test_init_db_adds_new_columns_to_existing_users_table(self, tmp_path):
        db_path = tmp_path / "legacy.db"
        legacy_engine = create_engine(
            f"sqlite:///{db_path}",
            connect_args={"check_same_thread": False},
        )
        with legacy_engine.begin() as conn:
            conn.exec_driver_sql(
                "CREATE TABLE users ("
                "id VARCHAR NOT NULL PRIMARY KEY,"
                " name VARCHAR NOT NULL,"
                " onboarding_complete BOOLEAN NOT NULL,"
                " observation_start DATETIME,"
                " created_at DATETIME NOT NULL,"
                " updated_at DATETIME NOT NULL)"
            )
            conn.exec_driver_sql(
                "INSERT INTO users (id, name, onboarding_complete,"
                " observation_start, created_at, updated_at)"
                " VALUES ('legacy', 'Legacy User', 0, NULL,"
                f" '{_utcnow().isoformat()}', '{_utcnow().isoformat()}')"
            )

        db_connection.init_db(legacy_engine)

        columns = {c["name"] for c in inspect(legacy_engine).get_columns("users")}
        assert {"permissions", "observation_days", "ai_enabled", "ai_model"} <= columns

        with Session(legacy_engine) as session:
            legacy_row = session.get(User, "legacy")
            assert legacy_row is not None
            assert legacy_row.permissions in (None, {}, "{}")
            assert legacy_row.observation_days == 14
            assert legacy_row.ai_enabled is True
            assert legacy_row.ai_model == "qwen2.5:7b-instruct"

        legacy_engine.dispose()
