"""Analysis API: local LLM status, dev test, and insight generation."""

from __future__ import annotations

from datetime import datetime
from typing import Annotated, Any

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, ConfigDict, Field
from sqlmodel import Session

from app.api.v1.onboarding import NO_USER_ID, current_user_id
from app.core.ai_config import load_effective_ai_config
from app.db.connection import get_session
from app.repositories.insights import InsightRepository
from app.services.ai.ollama_client import DEFAULT_SYSTEM_PROMPT, OllamaClient
from app.services.analysis.ai_analyzer import (
    AIDisabledError,
    AIAnalysisService,
    AIUnavailableError,
    NoBehaviorProfileError,
)
from app.services.analysis.knowledge_graph import KnowledgeGraphService
from app.services.analysis.predictive_insights import PredictiveInsightsService

router = APIRouter(prefix="/analysis", tags=["analysis"])

TEST_PROMPT_MAX_CHARS = 2000

SessionDep = Annotated[Session, Depends(get_session)]
UserIdDep = Annotated[str, Depends(current_user_id)]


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
def ai_status(session: SessionDep) -> AIStatusResponse:
    """Report whether the local LLM is enabled and reachable."""
    config = load_effective_ai_config(session)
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
def ai_test(payload: AITestRequest, session: SessionDep) -> AITestResponse:
    """Dev-only round trip against the local LLM with scope constraints."""
    config = load_effective_ai_config(session)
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


class InsightRead(BaseModel):
    """A single generated insight as returned by the API."""

    model_config = ConfigDict(from_attributes=True)

    id: str
    title: str
    description: str
    category: str
    evidence_ref: list[Any] = Field(default_factory=list)
    confidence: float = 0.0
    predictive: bool = False
    created_at: datetime


class InsightListResponse(BaseModel):
    """Page of stored insights plus the total count."""

    insights: list[InsightRead]
    total: int


class GenerateInsightsResponse(BaseModel):
    """Result of one insight-generation pass."""

    generated: int
    insights: list[InsightRead]


class GraphNode(BaseModel):
    """One knowledge-graph node (app, workflow, or friction)."""

    id: str
    type: str
    label: str
    weight: float = 0.0


class GraphEdge(BaseModel):
    """A directed relationship between two graph nodes."""

    source: str
    target: str
    relation: str


class KnowledgeGraphResponse(BaseModel):
    """Preview graph payload served directly (not persisted)."""

    generated_at: datetime
    nodes: list[GraphNode]
    edges: list[GraphEdge]


@router.get("/insights", response_model=InsightListResponse)
def list_insights(session: SessionDep, user_id: UserIdDep) -> InsightListResponse:
    """Generated insights for the current user, newest first."""
    insights = InsightRepository(session).get_multi(user_id)
    return InsightListResponse(insights=insights, total=len(insights))


@router.get("/insights/predictive", response_model=InsightListResponse)
def list_predictive_insights(
    session: SessionDep, user_id: UserIdDep
) -> InsightListResponse:
    """Time-triggered predictions only."""
    insights = InsightRepository(session).get_multi(user_id, predictive=True)
    return InsightListResponse(insights=insights, total=len(insights))


@router.post("/generate-predictions", response_model=GenerateInsightsResponse)
def generate_predictions(
    session: SessionDep, user_id: UserIdDep
) -> GenerateInsightsResponse:
    """Dev/admin trigger: one rule-based prediction pass (no LLM needed)."""
    generated = PredictiveInsightsService(session).generate_predictions(user_id)
    return GenerateInsightsResponse(generated=len(generated), insights=generated)


@router.get("/knowledge-graph", response_model=KnowledgeGraphResponse)
def knowledge_graph(
    session: SessionDep, user_id: UserIdDep
) -> KnowledgeGraphResponse:
    """Simplified graph of apps, workflows, and friction for the user."""
    return KnowledgeGraphService(session).build_graph(user_id)


@router.post("/generate", response_model=GenerateInsightsResponse)
def generate_insights(
    session: SessionDep, user_id: UserIdDep
) -> GenerateInsightsResponse:
    """Dev/admin trigger: one insight generation pass (local single-user app).

    Builds the behavior profile on demand when none exists yet, so the
    button works pre-observation instead of 409ing into a dead end.
    """
    if user_id == NO_USER_ID:
        raise HTTPException(status_code=409, detail="Complete onboarding first")
    config = load_effective_ai_config(session)
    service = AIAnalysisService(session, config=config)
    try:
        generated = service.generate_insights(user_id)
    except NoBehaviorProfileError:
        from app.services.analysis.behavior_engine import BehaviorEngineService

        BehaviorEngineService(session).build_profile(user_id)
        try:
            generated = service.generate_insights(user_id)
        except NoBehaviorProfileError as exc:
            raise HTTPException(status_code=409, detail=str(exc)) from exc
    except AIDisabledError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    except AIUnavailableError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    except Exception as exc:  # noqa: BLE001 - surfaced as 502 to the caller
        raise HTTPException(status_code=502, detail=f"LLM request failed: {exc}") from exc
    return GenerateInsightsResponse(generated=len(generated), insights=generated)
