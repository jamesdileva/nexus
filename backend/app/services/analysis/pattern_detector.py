"""PatternDetector: repeated application-sequence mining (stub until Phase 3)."""

from __future__ import annotations

from app.db.models import ActivityEvent, WorkflowPattern


class PatternDetector:
    """Detects repeated application sequences.

    Full SPADE-style sequential pattern mining arrives in Phase 3; this
    stub keeps the behavior engine runnable end-to-end.
    """

    def detect_workflows(self, events: list[ActivityEvent]) -> list[WorkflowPattern]:
        """Return detected workflow patterns (stub: always empty for now)."""
        return []

    def detect_cycles(self, events: list[ActivityEvent]) -> list[dict]:
        """Detect cyclical patterns such as A->B->C->A (stub: always empty)."""
        return []
