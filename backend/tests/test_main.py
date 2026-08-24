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


def test_lifespan_initializes_db_and_stops_collector() -> None:
    with (
        patch.object(main_module.connection, "init_db") as mock_init_db,
        patch.object(
            main_module, "run_collection_loop", _fake_collection_loop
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


def test_unhandled_exception_route_returns_json_500() -> None:
    @app.get("/_test-boom")
    def _boom() -> None:
        """Test-only route that always raises."""
        raise RuntimeError("boom")

    client = TestClient(app, raise_server_exceptions=False)
    response = client.get("/_test-boom")
    assert response.status_code == 500
    assert response.json() == {"detail": "Internal server error"}
