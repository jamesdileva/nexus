"""AIAnalyzer: prompt assembly for behavior-summary analysis (Sprint 20 slice).

Insight generation itself lands in Sprint 21; this module owns the
client wiring and the enforced recommendation-only system prompt.
"""

from __future__ import annotations

from app.core.ai_config import AIConfig, load_ai_config
from app.services.ai.ollama_client import DEFAULT_SYSTEM_PROMPT, OllamaClient


class AIAnalyzer:
    """Builds analysis prompts from behavior summaries and runs the LLM."""

    def __init__(
        self,
        config: AIConfig | None = None,
        client: OllamaClient | None = None,
    ) -> None:
        self.config = config or load_ai_config()
        self.client = client or OllamaClient(self.config)

    def build_summary_prompt(self, summary: dict) -> str:
        """Render a structured behavior summary as an LLM prompt."""
        return (
            "Analyze the following observed behavior summary. "
            "Identify productivity insights and software opportunities.\n"
            f"{summary!s}"
        )

    def analyze_summary(self, summary: dict) -> str:
        """Run one recommendation-only analysis pass over a summary."""
        return self.client.generate(
            self.build_summary_prompt(summary),
            system_prompt=DEFAULT_SYSTEM_PROMPT,
        )
