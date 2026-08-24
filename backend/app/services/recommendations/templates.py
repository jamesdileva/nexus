"""Opportunity templates and the engine that matches friction to them.

Implements Implementation Guide Section 11.1: each friction signal type maps
to one recommendation template whose fields render with signal-specific data.
"""

from __future__ import annotations

import json
from functools import lru_cache
from pathlib import Path
from typing import Any, Literal, Optional

from pydantic import BaseModel, Field

from app.db.models import BehaviorProfile

TEMPLATES_PATH = (
    Path(__file__).resolve().parents[2] / "data" / "recommendation_templates.json"
)


class _FormatValues(dict):
    """String-format mapping that renders unknown placeholders as empty."""

    def __missing__(self, key: str) -> str:
        return ""


class RecommendationTemplate(BaseModel):
    """One friction-to-opportunity mapping (Impl Guide Section 11.1)."""

    name: str
    friction_type: str
    title_template: str
    description_template: str
    category: Literal["app_idea", "automation", "workflow_improvement"]
    default_confidence: float = Field(ge=0.0, le=1.0)
    benefit_estimate_template: str
    benefit_hours_per_month: float = 0.0


class RenderedRecommendation(BaseModel):
    """A fully rendered recommendation draft ready for scoring/persistence."""

    friction_type: str
    title: str
    description: str
    category: Literal["app_idea", "automation", "workflow_improvement"]
    confidence: float
    potential_benefit: str
    benefit_hours_per_month: float = 0.0
    evidence: list[str] = Field(default_factory=list)


@lru_cache(maxsize=1)
def load_templates() -> tuple[RecommendationTemplate, ...]:
    """Templates from backend/app/data/recommendation_templates.json."""
    with TEMPLATES_PATH.open(encoding="utf-8") as handle:
        entries = json.load(handle)
    return tuple(RecommendationTemplate.model_validate(entry) for entry in entries)


class TemplateEngine:
    """Matches friction signals to templates and renders them with data."""

    @staticmethod
    def match_template(friction_signal: dict[str, Any]) -> Optional[RecommendationTemplate]:
        """First template whose friction_type equals the signal type, or None."""
        signal_type = str(friction_signal.get("type", ""))
        for template in load_templates():
            if template.friction_type == signal_type:
                return template
        return None

    @staticmethod
    def render_template(
        template: RecommendationTemplate,
        friction_signal: dict[str, Any],
        profile: Optional[BehaviorProfile] = None,
    ) -> RenderedRecommendation:
        """Fill template fields with friction-specific counts and context."""
        values = _FormatValues(
            name=template.name,
            count=friction_signal.get("count", ""),
            threshold=friction_signal.get("threshold", ""),
            severity=friction_signal.get("severity", ""),
            context=friction_signal.get("context", ""),
            interest=(profile.interests or [""])[0] if profile else "",
        )
        return RenderedRecommendation(
            friction_type=template.friction_type,
            title=template.title_template.format_map(values),
            description=template.description_template.format_map(values),
            category=template.category,
            confidence=template.default_confidence,
            potential_benefit=template.benefit_estimate_template.format_map(values),
            benefit_hours_per_month=template.benefit_hours_per_month,
            evidence=[
                f"{friction_signal.get('type', 'unknown')}: "
                f"{friction_signal.get('context', '')}"
            ],
        )
