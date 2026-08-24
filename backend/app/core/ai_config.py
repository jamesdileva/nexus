"""AI (local LLM) configuration, environment-driven.

Defaults follow Implementation Guide Section 10. AI is disabled until the
user explicitly enables it; all processing stays on-device via Ollama.
"""

from __future__ import annotations

import os

from pydantic import BaseModel, Field


class AIConfig(BaseModel):
    """Runtime settings for the local LLM integration."""

    enabled: bool = False
    endpoint: str = "http://127.0.0.1:11434"
    model: str = "llama3"
    max_tokens: int = Field(default=2048, ge=1)
    temperature: float = Field(default=0.3, ge=0.0, le=2.0)


def load_ai_config() -> AIConfig:
    """Build an :class:`AIConfig` from NEXUS_AI_* environment variables."""
    values: dict[str, object] = {}
    env_map: dict[str, tuple[str, type]] = {
        "enabled": ("NEXUS_AI_ENABLED", bool),
        "endpoint": ("NEXUS_AI_ENDPOINT", str),
        "model": ("NEXUS_AI_MODEL", str),
        "max_tokens": ("NEXUS_AI_MAX_TOKENS", int),
        "temperature": ("NEXUS_AI_TEMPERATURE", float),
    }
    for field_name, (env_var, cast) in env_map.items():
        raw = os.environ.get(env_var)
        if raw is None or raw == "":
            continue
        if cast is bool:
            values[field_name] = raw.strip().lower() in {"1", "true", "yes", "on"}
        else:
            values[field_name] = cast(raw)  # type: ignore[call-arg]
    return AIConfig(**values)  # type: ignore[arg-type]
