"""Ollama HTTP client with mandatory local-LLM audit logging.

All interactions are appended to ``logs/llm_audit.log`` as JSON lines
(metadata only — prompt text is never written to disk). The system prompt
enforces the recommendation-only scope constraint (AGENTS.md rule 10).
"""

from __future__ import annotations

import json
import time
import urllib.error
import urllib.request
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Optional

from app.core.ai_config import AIConfig

DEFAULT_SYSTEM_PROMPT = """You are Nexus, a personal productivity insight assistant. You help users discover
software opportunities and workflow improvements based on their observed digital
behavior patterns.

STRICT RULES:
1. You may only suggest software concepts, app ideas, or workflow improvements.
2. You may NEVER suggest generating, writing, or producing source code.
3. Every recommendation must be traceable to observed behavior patterns.
4. All analysis is based on behavior summaries, never raw personal content.
5. Be transparent about why each recommendation was made.

Return a JSON object with "insights" and "recommendations" arrays."""

REQUEST_TIMEOUT_SECONDS = 600


class LLMAuditLogger:
    """Append-only JSONL audit trail of every LLM interaction."""

    def __init__(self, path: Optional[Path] = None) -> None:
        self.path = path or Path("logs") / "llm_audit.log"

    def log(self, event: str, **fields: Any) -> None:
        """Record one interaction event (metadata only)."""
        entry = {
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "event": event,
            **fields,
        }
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with self.path.open("a", encoding="utf-8") as handle:
            handle.write(json.dumps(entry) + "\n")


class OllamaClient:
    """Minimal synchronous client for a local Ollama server.

    Only ``127.0.0.1`` endpoints are honored; the client refuses remote
    endpoints to preserve the local-first privacy guarantee.
    """

    def __init__(
        self,
        config: AIConfig,
        audit_logger: Optional[LLMAuditLogger] = None,
    ) -> None:
        host = urllib.request.urlparse(config.endpoint).hostname or ""
        if host not in {"127.0.0.1", "localhost", "::1"}:
            raise ValueError("AI endpoint must be local (127.0.0.1) per privacy rules")
        self.config = config
        self.audit_logger = audit_logger or LLMAuditLogger()

    def _request_json(self, method: str, path: str, payload: dict[str, Any]) -> dict[str, Any]:
        """Perform one JSON request against the Ollama HTTP API."""
        url = f"{self.config.endpoint.rstrip('/')}{path}"
        data = json.dumps(payload).encode("utf-8")
        request = urllib.request.Request(
            url,
            data=data if method == "POST" else None,
            headers={"Content-Type": "application/json"},
            method=method,
        )
        with urllib.request.urlopen(request, timeout=REQUEST_TIMEOUT_SECONDS) as response:
            return json.loads(response.read().decode("utf-8"))

    def is_available(self) -> bool:
        """True when the Ollama server answers its model-list endpoint."""
        try:
            self._request_json("GET", "/api/tags", {})
        except (urllib.error.URLError, TimeoutError, ValueError, json.JSONDecodeError):
            return False
        return True

    def get_models(self) -> list[str]:
        """Names of models available locally, empty when unreachable."""
        try:
            body = self._request_json("GET", "/api/tags", {})
        except (urllib.error.URLError, TimeoutError, ValueError, json.JSONDecodeError):
            return []
        return [entry.get("name", "") for entry in body.get("models", [])]

    def generate(
        self,
        prompt: str,
        system_prompt: Optional[str] = None,
        model: Optional[str] = None,
    ) -> str:
        """Generate one completion via ``/api/generate`` (non-streaming)."""
        resolved_model = model or self.config.model
        payload = {
            "model": resolved_model,
            "prompt": prompt,
            "system": system_prompt or DEFAULT_SYSTEM_PROMPT,
            "stream": False,
            "options": {
                "num_predict": self.config.max_tokens,
                "temperature": self.config.temperature,
            },
        }
        started = time.monotonic()
        try:
            body = self._request_json("POST", "/api/generate", payload)
        except (urllib.error.URLError, TimeoutError, json.JSONDecodeError) as exc:
            self.audit_logger.log(
                "generate_error",
                model=resolved_model,
                prompt_chars=len(prompt),
                error=str(exc),
            )
            raise
        duration_ms = int((time.monotonic() - started) * 1000)
        self.audit_logger.log(
            "generate",
            model=resolved_model,
            prompt_chars=len(prompt),
            response_chars=len(body.get("response", "")),
            duration_ms=duration_ms,
        )
        return str(body.get("response", ""))
