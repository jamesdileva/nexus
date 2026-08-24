"""Analysis API: local LLM status and dev-only connectivity test."""

from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

from app.core.ai_config import load_ai_config
from app.services.ai.ollama_client import DEFAULT_SYSTEM_PROMPT, OllamaClient

router = APIRouter(prefix="/analysis", tags=["analysis"])

TEST_PROMPT_MAX_CHARS = 2000


class AIStatusResponse(BaseModel):
    """Local LLM availability for the UI status indicator."""

    enabled: bool
    available: bool
    endpoint: str
    model: str
    models: list[str] = Field(default_factory=list)
    system_prompt_enforces_recommendation_only: bool = True


class AITestRequest(BaseModel):
    """One-shot dev test prompt."""

    prompt: str = Field(min_length=1, max_length=TEST_PROMPT_MAX_CHARS)


class AITestResponse(BaseModel):
    """Raw completion plus the enforced system prompt."""

    response: str
    model: str
    system_prompt_preview: str


@router.get("/ai-status", response_model=AIStatusResponse)
def ai_status() -> AIStatusResponse:
    """Report whether the local LLM is enabled and reachable."""
    config = load_ai_config()
    models: list[str] = []
    available = False
    if config.enabled:
        client = OllamaClient(config)
        models = client.get_models()
        available = bool(models)
    else:
        available = False
    return AIStatusResponse(
        enabled=config.enabled,
        available=available,
        endpoint=config.endpoint,
        model=config.model,
        models=models,
    )


@router.post("/test", response_model=AITestResponse)
def ai_test(payload: AITestRequest) -> AITestResponse:
    """Dev-only round trip against the local LLM with scope constraints."""
    config = load_ai_config()
    if not config.enabled:
        raise HTTPException(status_code=503, detail="AI is disabled in configuration")
    client = OllamaClient(config)
    if not client.is_available():
        raise HTTPException(status_code=503, detail="Ollama is not reachable")
    try:
        response = client.generate(payload.prompt, system_prompt=DEFAULT_SYSTEM_PROMPT)
    except Exception as exc:  # noqa: BLE001 - surfaced as 502 to the caller
        raise HTTPException(status_code=502, detail=f"LLM request failed: {exc}") from exc
    return AITestResponse(
        response=response,
        model=config.model,
        system_prompt_preview=DEFAULT_SYSTEM_PROMPT[:120],
    )
