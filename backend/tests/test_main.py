"""Tests for app entry point: lifespan startup/shutdown and error handling."""

import asyncio
import json
from unittest.mock import patch

from fastapi.testclient import TestClient

import app.main as main_module
from app.main import app, unhandled_exception_handler


async def _fake_collection_loop() -> None:
    """Stand-in for the real collector: blocks until cancelled."""
    await asyncio.sleep(3600)


async def _fake_schedule_daily(*args, **kwargs) -> None:
    """Stand-in for the scheduler: blocks until cancelled (no real DB)."""
    await asyncio.sleep(3600)


def test_lifespan_initializes_db_and_stops_collector() -> None:
    with (
        patch.object(main_module.connection, "init_db") as mock_init_db,
        patch.object(
            main_module, "run_collection_loop", _fake_collection_loop
        ),
        patch.object(
            main_module.RecommendationScheduler,
            "schedule_daily",
            _fake_schedule_daily,
        ),
    ):
        with TestClient(app) as client:
            response = client.get("/health")
            assert response.status_code == 200
            mock_init_db.assert_called_once()


def test_unhandled_exception_returns_structured_500() -> None:
    request = type("RequestStub", (), {})()
    response = asyncio.run(
        unhandled_exception_handler(request, RuntimeError("boom"))
    )
    assert response.status_code == 500
    assert json.loads(bytes(response.body)) == {
        "detail": "Internal server error"
    }


ALLOWED_ORIGIN = "http://localhost:5173"


def test_allowed_origin_gets_cors_headers() -> None:
    client = TestClient(app)
    response = client.get("/health", headers={"Origin": ALLOWED_ORIGIN})
    assert response.status_code == 200
    assert response.headers["access-control-allow-origin"] == ALLOWED_ORIGIN
    assert response.headers["access-control-allow-credentials"] == "true"


def test_unknown_origin_gets_no_cors_headers() -> None:
    client = TestClient(app)
    response = client.get("/health", headers={"Origin": "https://evil.example"})
    assert response.status_code == 200
    assert "access-control-allow-origin" not in response.headers


TAURI_WINDOWS_ORIGIN = "http://tauri.localhost"


def test_tauri_webview_origin_gets_cors_headers() -> None:
    """The packaged desktop webview calls the API cross-origin; it must be
    served CORS headers or react-query sees every request blocked."""
    client = TestClient(app)
    response = client.get("/health", headers={"Origin": TAURI_WINDOWS_ORIGIN})
    assert response.status_code == 200
    assert (
        response.headers["access-control-allow-origin"] == TAURI_WINDOWS_ORIGIN
    )
    assert response.headers["access-control-allow-credentials"] == "true"


def test_preflight_allows_used_methods_and_content_type() -> None:
    client = TestClient(app)
    response = client.options(
        "/api/v1/settings",
        headers={
            "Origin": ALLOWED_ORIGIN,
            "Access-Control-Request-Method": "PUT",
            "Access-Control-Request-Headers": "content-type",
        },
    )
    assert response.status_code == 200
    assert response.headers["access-control-allow-origin"] == ALLOWED_ORIGIN
    assert "content-type" in response.headers["access-control-allow-headers"].lower()


def test_preflight_rejects_unused_method() -> None:
    client = TestClient(app)
    response = client.options(
        "/health",
        headers={
            "Origin": ALLOWED_ORIGIN,
            "Access-Control-Request-Method": "PATCH",
        },
    )
    assert response.status_code == 400
    assert "patch" not in response.headers.get(
        "access-control-allow-methods", ""
    ).lower()


def test_preflight_rejects_unlisted_header() -> None:
    client = TestClient(app)
    response = client.options(
        "/health",
        headers={
            "Origin": ALLOWED_ORIGIN,
            "Access-Control-Request-Method": "PUT",
            "Access-Control-Request-Headers": "x-custom-token",
        },
    )
    assert response.status_code == 400
    assert "x-custom-token" not in response.headers.get(
        "access-control-allow-headers", ""
    ).lower()


def test_unhandled_exception_route_returns_json_500() -> None:
    @app.get("/_test-boom")
    def _boom() -> None:
        """Test-only route that always raises."""
        raise RuntimeError("boom")

    client = TestClient(app, raise_server_exceptions=False)
    response = client.get("/_test-boom")
    assert response.status_code == 500
    assert response.json() == {"detail": "Internal server error"}
