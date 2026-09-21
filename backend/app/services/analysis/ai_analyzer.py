"""AIAnalysisService: generates human-readable insights from behavior data.

Builds a structured behavior summary (aggregates only, never raw personal
content), sends it to the local LLM under the scope-constraining system
prompt, parses the structured response, and persists insights with
evidence references. Every LLM interaction is audited by OllamaClient.
"""

from __future__ import annotations

import json
from datetime import datetime, timedelta
from typing import Any, Literal

from pydantic import BaseModel, Field, ValidationError
from sqlmodel import Session, func, select

from app.core.ai_config import AIConfig, load_ai_config
from app.db.models import ActivityEvent, BehaviorProfile, Insight, WorkflowPattern
from app.repositories.behavior import BehaviorRepository
from app.repositories.insights import InsightCreate, InsightRepository
from app.services.ai.ollama_client import DEFAULT_SYSTEM_PROMPT, OllamaClient
from app.services.analysis.behavior_engine import load_categories

TOP_APPLICATIONS_LIMIT = 5
SUMMARY_WINDOW_DAYS = 30
MS_PER_HOUR = 3_600_000
# Prompt budget guards: full workflow dumps drown the instruction, and models
# then ramble in prose instead of returning the required JSON shape.
SUMMARY_MAX_WORKFLOWS = 8
SUMMARY_MAX_SEQUENCE_APPS = 6
SUMMARY_MAX_INSIGHTS = 5


class AIDisabledError(RuntimeError):
    """Raised when insight generation is requested while AI is disabled."""


class AIUnavailableError(RuntimeError):
    """Raised when the local LLM server cannot be reached."""


class NoBehaviorProfileError(RuntimeError):
    """Raised when no behavior profile exists for the user yet."""


class InsightDraft(BaseModel):
    """One parsed LLM insight before persistence."""

    title: str = Field(min_length=1, max_length=200)
    description: str = Field(min_length=1, max_length=2000)
    category: Literal["app_idea", "automation", "workflow_improvement"]
    evidence: list[str] = Field(default_factory=list)


def _normalize_title(title: str) -> str:
    """Case- and whitespace-insensitive title key for dedupe checks."""
    return " ".join(title.strip().lower().split())


class AIAnalysisService:
    """Produces and stores insights from the user's behavior profile."""

    def __init__(
        self,
        session: Session,
        config: AIConfig | None = None,
        client: OllamaClient | None = None,
    ) -> None:
        self.session = session
        self.config = config or load_ai_config()
        self.client = client or OllamaClient(self.config)

    def generate_insights(self, user_id: str) -> list[Insight]:
        """Run one analysis pass and persist the resulting insights.

        Idempotent like the other generators: drafts whose normalized title
        is already stored (or repeats within this run) are skipped, so
        re-running on unchanged data stores nothing new but still succeeds.
        """
        if not self.config.enabled:
            raise AIDisabledError("AI is disabled in configuration")
        profile = BehaviorRepository(self.session).get_latest_profile(user_id)
        if profile is None:
            raise NoBehaviorProfileError("No behavior profile has been generated yet")
        if not self.client.is_available():
            raise AIUnavailableError("Ollama is not reachable")
        prompt = self.build_summary_prompt(self._build_behavior_summary(profile))
        response = self.client.generate(
            prompt, system_prompt=self._build_system_prompt()
        )
        repository = InsightRepository(self.session)
        known_titles = {
            _normalize_title(title)
            for title in repository.existing_titles(user_id)
        }
        created: list[Insight] = []
        for draft in self._dedupe_drafts(self._parse_insights(response)):
            if _normalize_title(draft.title) in known_titles:
                continue
            created.append(
                repository.create(
                    InsightCreate(
                        user_id=user_id,
                        title=draft.title,
                        description=draft.description,
                        category=draft.category,
                        evidence_ref=draft.evidence,
                    )
                )
            )
            known_titles.add(_normalize_title(draft.title))
        return created

    @staticmethod
    def build_summary_prompt(summary: dict) -> str:
        """Render a structured behavior summary as an LLM prompt."""
        return (
            "Analyze the following observed behavior summary (JSON). "
            "Identify productivity insights and software opportunities.\n"
            f"{json.dumps(summary, sort_keys=True)}\n"
            "Respond with ONLY a JSON object (no prose, no markdown fences) "
            "of the exact form:\n"
            '{"insights": [{"title": "<short title>", '
            '"description": "<one or two sentences>", '
            '"category": "app_idea|automation|workflow_improvement", '
            '"evidence": ["<friction-signal type or workflow name from the summary>"]}], '
            '"recommendations": []}\n'
            f"Return at most {SUMMARY_MAX_INSIGHTS} insights, each grounded in "
            "the summary above."
        )

    @staticmethod
    def _build_system_prompt() -> str:
        """The scope-constraining system prompt (Impl Guide Section 10)."""
        return DEFAULT_SYSTEM_PROMPT

    @classmethod
    def _app_category(cls, application: str) -> str:
        """Map a process name to its category ("Other" when unknown)."""
        name = application.replace("\\", "/").rsplit("/", 1)[-1].lower()
        return load_categories()["applications"].get(name, "Other")

    def _top_applications(
        self, user_id: str, window_start: datetime
    ) -> list[dict[str, Any]]:
        """Top applications by total engaged hours inside the window."""
        statement = (
            select(ActivityEvent.application, func.sum(ActivityEvent.duration_ms))
            .where(
                ActivityEvent.user_id == user_id,
                ActivityEvent.timestamp >= window_start,
            )
            .group_by(ActivityEvent.application)
            .order_by(func.sum(ActivityEvent.duration_ms).desc())
            .limit(TOP_APPLICATIONS_LIMIT)
        )
        return [
            {
                "application": application,
                "hours": round((total_ms or 0) / MS_PER_HOUR, 1),
                "category": self._app_category(application),
            }
            for application, total_ms in self.session.exec(statement).all()
        ]

    def _build_behavior_summary(self, profile: BehaviorProfile) -> dict[str, Any]:
        """Aggregate-only JSON summary of the profile (no raw personal data).

        Workflows are capped to the highest-confidence few with truncated
        sequences so the summary stays a prompt, not a data dump.
        """
        patterns: list[WorkflowPattern] = []
        for workflow_id in profile.workflows or []:
            pattern = self.session.get(WorkflowPattern, workflow_id)
            if pattern is not None:
                patterns.append(pattern)
        patterns.sort(key=lambda item: item.confidence, reverse=True)
        workflows = [
            {
                "name": pattern.name,
                "sequence": list(pattern.sequence or [])[
                    :SUMMARY_MAX_SEQUENCE_APPS
                ],
                "frequency": pattern.frequency,
                "consistency": pattern.consistency,
            }
            for pattern in patterns[:SUMMARY_MAX_WORKFLOWS]
        ]
        profile_data = profile.profile_data or {}
        confidence = profile_data.get("interest_confidence", {})
        summary = {
            "observation": {
                "event_count": profile_data.get("event_count", 0),
                "browser_visit_count": profile_data.get("browser_visit_count", 0),
                "friction_score": profile.friction_score,
            },
            "top_applications": self._top_applications(
                profile.user_id,
                profile.generated_at - timedelta(days=SUMMARY_WINDOW_DAYS),
            ),
            "workflows": workflows,
            "friction_signals": [
                {
                    key: signal[key]
                    for key in (
                        "type",
                        "severity",
                        "count",
                        "threshold",
                        "context",
                        "recommendation_hint",
                    )
                    if key in signal
                }
                for signal in profile.pain_points or []
            ],
            "interests": [
                {"name": name, "confidence": confidence.get(name)}
                for name in profile.interests or []
            ],
        }
        return summary

    @staticmethod
    def _dedupe_drafts(drafts: list[InsightDraft]) -> list[InsightDraft]:
        """Collapse same-title drafts within one run, keeping the first."""
        seen: set[str] = set()
        unique: list[InsightDraft] = []
        for draft in drafts:
            key = _normalize_title(draft.title)
            if key in seen:
                continue
            seen.add(key)
            unique.append(draft)
        return unique

    @staticmethod
    def _parse_insights(response: str) -> list[InsightDraft]:
        """Parse the LLM completion into validated drafts; skip bad entries."""
        text = response.strip()
        if text.startswith("```"):
            newline = text.find("\n")
            text = text[newline + 1 :] if newline != -1 else text[3:]
            if text.rstrip().endswith("```"):
                text = text.rstrip()[:-3]
            text = text.strip()
        try:
            body = json.loads(text)
        except json.JSONDecodeError:
            return []
        if not isinstance(body, dict) or not isinstance(body.get("insights"), list):
            return []
        drafts: list[InsightDraft] = []
        for entry in body["insights"]:
            try:
                drafts.append(InsightDraft.model_validate(entry))
            except (ValidationError, ValueError):
                continue
        return drafts
