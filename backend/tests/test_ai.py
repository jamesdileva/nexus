"""Sprint 20: Ollama client, AI config, audit logging, and analysis API."""

from __future__ import annotations

import json
import urllib.error
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from sqlmodel import Session

from app.core.ai_config import AIConfig, load_ai_config, load_effective_ai_config
from app.db.connection import get_session
from app.main import app
from app.services.ai.ollama_client import (
    DEFAULT_SYSTEM_PROMPT,
    LLMAuditLogger,
    OllamaClient,
)


@pytest.fixture(name="ai_config")
def fixture_ai_config() -> AIConfig:
    return AIConfig(enabled=True)


@pytest.fixture(name="audit_path")
def fixture_audit_path(tmp_path: Path) -> Path:
    return tmp_path / "logs" / "llm_audit.log"


def _patch_request(monkeypatch: pytest.MonkeyPatch, responder) -> None:
    monkeypatch.setattr(OllamaClient, "_request_json", staticmethod(responder))


class TestAIConfig:
    def test_defaults_match_implementation_guide(self) -> None:
        config = AIConfig()
        assert config.enabled is False
        assert config.endpoint == "http://127.0.0.1:11434"
        assert config.model == "qwen2.5:7b-instruct"
        assert config.max_tokens == 2048
        assert config.temperature == 0.3

    def test_loads_from_environment(self, monkeypatch: pytest.MonkeyPatch) -> None:
        monkeypatch.setenv("NEXUS_AI_ENABLED", "true")
        monkeypatch.setenv("NEXUS_AI_MODEL", "qwen2")
        monkeypatch.setenv("NEXUS_AI_MAX_TOKENS", "512")
        monkeypatch.setenv("NEXUS_AI_TEMPERATURE", "0.7")
        config = load_ai_config()
        assert config.enabled is True
        assert config.model == "qwen2"
        assert config.max_tokens == 512
        assert config.temperature == 0.7

    def test_disabled_by_default_without_env(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        for var in (
            "NEXUS_AI_ENABLED",
            "NEXUS_AI_ENDPOINT",
            "NEXUS_AI_MODEL",
            "NEXUS_AI_MAX_TOKENS",
            "NEXUS_AI_TEMPERATURE",
        ):
            monkeypatch.delenv(var, raising=False)
        assert load_ai_config().enabled is False

    def test_rejects_remote_endpoint(self) -> None:
        with pytest.raises(ValueError):
            OllamaClient(AIConfig(endpoint="http://10.0.0.5:11434"))


class TestOllamaClient:
    def test_is_available_true_when_tags_responds(
        self, ai_config: AIConfig, audit_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        client = OllamaClient(ai_config, LLMAuditLogger(audit_path))
        _patch_request(
            monkeypatch,
            lambda method, path, payload: {"models": [{"name": "llama3"}]},
        )
        assert client.is_available() is True

    def test_is_available_false_on_connection_error(
        self, ai_config: AIConfig, audit_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        client = OllamaClient(ai_config, LLMAuditLogger(audit_path))

        def raise_url_error(method: str, path: str, payload: dict):
            raise urllib.error.URLError("connection refused")

        _patch_request(monkeypatch, raise_url_error)
        assert client.is_available() is False

    def test_get_models_lists_names(
        self, ai_config: AIConfig, audit_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        client = OllamaClient(ai_config, LLMAuditLogger(audit_path))
        body = {
            "models": [{"name": "llama3"}, {"name": "mistral"}, {}],
        }
        _patch_request(monkeypatch, lambda m, p, payload: body)
        assert client.get_models() == ["llama3", "mistral", ""]

    def test_generate_returns_text_and_audits(
        self,
        ai_config: AIConfig,
        audit_path: Path,
        monkeypatch: pytest.MonkeyPatch,
    ) -> None:
        logger = LLMAuditLogger(audit_path)
        client = OllamaClient(ai_config, logger)

        captured: dict = {}

        def fake_request(method: str, path: str, payload: dict):
            captured.update(method=method, path=path, payload=payload)
            return {"response": "Insight: heavy IDE usage detected."}

        _patch_request(monkeypatch, fake_request)
        result = client.generate("Summarize behavior.")
        assert result == "Insight: heavy IDE usage detected."
        assert captured["method"] == "POST"
        assert captured["path"] == "/api/generate"
        assert captured["payload"]["model"] == "qwen2.5:7b-instruct"
        assert captured["payload"]["system"] == DEFAULT_SYSTEM_PROMPT
        assert captured["payload"]["stream"] is False

        entry = json.loads(audit_path.read_text(encoding="utf-8").splitlines()[-1])
        assert entry["event"] == "generate"
        assert entry["model"] == "qwen2.5:7b-instruct"
        assert entry["prompt_chars"] > 0
        assert "Summarize" not in json.dumps(entry)

    def test_generate_failure_logs_error(
        self,
        ai_config: AIConfig,
        audit_path: Path,
        monkeypatch: pytest.MonkeyPatch,
    ) -> None:
        client = OllamaClient(ai_config, LLMAuditLogger(audit_path))

        def raise_url_error(method: str, path: str, payload: dict):
            raise urllib.error.URLError("boom")

        _patch_request(monkeypatch, raise_url_error)
        with pytest.raises(urllib.error.URLError):
            client.generate("hello")
        entry = json.loads(audit_path.read_text(encoding="utf-8"))
        assert entry["event"] == "generate_error"


class TestSystemPrompt:
    def test_enforces_recommendation_only_scope(self) -> None:
        lowered = DEFAULT_SYSTEM_PROMPT.lower()
        assert "never suggest generating" in lowered
        assert "behavior summaries, never raw personal content" in lowered
        assert "recommendations" in lowered


class TestAnalysisAPI:
    @pytest.fixture(name="api_client")
    def fixture_api_client(self, engine):
        """TestClient wired to the in-memory engine via dependency override."""

        def _override_session():
            with Session(engine) as session:
                yield session

        app.dependency_overrides[get_session] = _override_session
        client = TestClient(app)
        yield client
        app.dependency_overrides.clear()

    def test_ai_status_disabled_by_default(
        self, api_client, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        for var in ("NEXUS_AI_ENABLED", "NEXUS_AI_ENDPOINT", "NEXUS_AI_MODEL"):
            monkeypatch.delenv(var, raising=False)
        response = api_client.get("/api/v1/analysis/ai-status")
        assert response.status_code == 200
        body = response.json()
        assert body["enabled"] is False
        assert body["available"] is False

    def test_ai_status_honors_settings_row_without_env(
        self, api_client, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        for var in ("NEXUS_AI_ENABLED", "NEXUS_AI_ENDPOINT", "NEXUS_AI_MODEL"):
            monkeypatch.delenv(var, raising=False)
        updated = api_client.put(
            "/api/v1/settings",
            json={"ai_enabled": True, "ai_model": "qwen2.5:7b-instruct"},
        )
        assert updated.status_code == 200
        body = api_client.get("/api/v1/analysis/ai-status").json()
        assert body["enabled"] is True
        assert body["model"] == "qwen2.5:7b-instruct"

    def test_ai_status_env_overrides_settings_row(
        self, api_client, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        api_client.put(
            "/api/v1/settings",
            json={"ai_enabled": True, "ai_model": "qwen2.5:7b-instruct"},
        )
        monkeypatch.setenv("NEXUS_AI_ENABLED", "false")
        monkeypatch.setenv("NEXUS_AI_MODEL", "llama3.1:8b")
        body = api_client.get("/api/v1/analysis/ai-status").json()
        assert body["enabled"] is False
        assert body["model"] == "llama3.1:8b"

    def test_effective_config_falls_back_without_user(
        self, engine, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        for var in ("NEXUS_AI_ENABLED", "NEXUS_AI_MODEL"):
            monkeypatch.delenv(var, raising=False)
        with Session(engine) as session:
            config = load_effective_ai_config(session)
        assert config.enabled is False
        assert config.model == "qwen2.5:7b-instruct"

    def test_ai_status_reports_unreachable_when_enabled_but_down(
        self, api_client, ai_config: AIConfig, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        monkeypatch.setenv("NEXUS_AI_ENABLED", "true")

        def raise_url_error(method: str, path: str, payload: dict):
            raise urllib.error.URLError("down")

        _patch_request(monkeypatch, raise_url_error)
        response = api_client.get("/api/v1/analysis/ai-status")
        assert response.status_code == 200
        body = response.json()
        assert body["enabled"] is True
        assert body["available"] is False

    def test_ai_test_returns_completion(
        self, api_client, ai_config: AIConfig, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        monkeypatch.setenv("NEXUS_AI_ENABLED", "true")
        responses = iter(
            [
                {"models": [{"name": "llama3"}]},
                {"response": "ok"},
            ]
        )
        _patch_request(monkeypatch, lambda m, p, payload: next(responses))
        response = api_client.post(
            "/api/v1/analysis/test", json={"prompt": "ping"}
        )
        assert response.status_code == 200
        body = response.json()
        assert body["response"] == "ok"
        assert body["model"] == "qwen2.5:7b-instruct"

    def test_ai_test_503_when_disabled(
        self, api_client, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        monkeypatch.delenv("NEXUS_AI_ENABLED", raising=False)
        response = api_client.post(
            "/api/v1/analysis/test", json={"prompt": "ping"}
        )
        assert response.status_code == 503
