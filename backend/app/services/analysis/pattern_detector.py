"""PatternDetector: SPADE-style repeated application-sequence mining."""

from __future__ import annotations

from datetime import datetime
from uuid import uuid4

from app.db.models import ActivityEvent, WorkflowPattern
from app.services.processing.aggregator import ProcessingService

MIN_SUPPORT = 5  # occurrences required for a frequent pattern (docs 9.2)
MIN_PATTERN_APPS = 2  # patterns must span at least two distinct apps
HALF_LIFE_DAYS = 14.0  # recency weight half-life


def _app_name(event: ActivityEvent) -> str:
    """Normalized process name used as the sequence symbol."""
    return (event.application or "").replace("\\", "/").rsplit("/", 1)[-1].lower()


def _recency_weight(last_seen: datetime, now: datetime) -> float:
    """Exponential decay with a 14-day half-life, in [0.0, 1.0]."""
    seconds = max((now - last_seen).total_seconds(), 0.0)
    return 0.5 ** (seconds / 86400 / HALF_LIFE_DAYS)


class PatternDetector:
    """Detects repeated application sequences from app_focus events.

    Sessions follow the ProcessingService rule (>30-minute gap splits);
    consecutive repeats of the same app collapse to one step so only real
    app-to-app transitions are mined.
    """

    def detect_workflows(
        self,
        events: list[ActivityEvent],
        user_id: str = "",
        now: datetime | None = None,
    ) -> list[WorkflowPattern]:
        """Mine frequent sequences and return WorkflowPattern objects."""
        focused = sorted(
            (event for event in events if event.event_type == "app_focus"),
            key=lambda event: event.timestamp,
        )
        if not focused:
            return []

        session_steps = [self._session_steps(batch) for batch in ProcessingService.detect_sessions(focused)]
        sequences = [[name for name, _start, _end in steps] for steps in session_steps]
        counts = self.find_sequential_patterns(sequences, MIN_SUPPORT)
        if not counts:
            return []

        consistency = self.calculate_consistency(counts, len(session_steps))
        max_frequency = max(counts.values())
        moment = now or max(event.timestamp for event in focused)

        workflows: list[WorkflowPattern] = []
        for pattern in sorted(counts, key=lambda item: (-counts[item], item)):
            first_seen, last_seen = self._pattern_bounds(list(pattern), session_steps)
            confidence = self.calculate_confidence(
                counts[pattern] / max_frequency,
                consistency[pattern],
                _recency_weight(last_seen or moment, moment),
            )
            workflows.append(
                WorkflowPattern(
                    id=str(uuid4()),
                    user_id=user_id,
                    name=" -> ".join(pattern),
                    sequence=list(pattern),
                    frequency=counts[pattern],
                    consistency=consistency[pattern],
                    confidence=confidence,
                    first_seen=first_seen or moment,
                    last_seen=last_seen or moment,
                )
            )
        return sorted(workflows, key=lambda workflow: -workflow.confidence)

    def find_sequential_patterns(
        self, sequences: list[list[str]], min_support: int
    ) -> dict[tuple[str, ...], int]:
        """Count contiguous n-grams (n >= 2); keep support >= min_support.

        Grams spanning a single distinct app are ignored: frequency of one
        app alone is not a workflow.
        """
        counts: dict[tuple[str, ...], int] = {}
        for sequence in sequences:
            for length in range(MIN_PATTERN_APPS, len(sequence) + 1):
                for start in range(len(sequence) - length + 1):
                    gram = tuple(sequence[start : start + length])
                    if len(set(gram)) == 1:
                        continue
                    counts[gram] = counts.get(gram, 0) + 1
        return {
            pattern: count
            for pattern, count in counts.items()
            if count >= min_support
        }

    def calculate_consistency(
        self, patterns: dict[tuple[str, ...], int], sessions: int
    ) -> dict[tuple[str, ...], float]:
        """Occurrences divided by unique sessions, clamped to [0.0, 1.0].

        An n-gram may repeat within one session, so raw occurrences can
        exceed the session count.
        """
        if sessions <= 0:
            return {pattern: 0.0 for pattern in patterns}
        return {
            pattern: round(min(count / sessions, 1.0), 4)
            for pattern, count in patterns.items()
        }

    def calculate_confidence(
        self, frequency: float, consistency: float, recency: float
    ) -> float:
        """Composite score frequency x consistency x recency, clamped to [0, 1]."""
        factors = (max(frequency, 0.0), max(consistency, 0.0), max(recency, 0.0))
        score = factors[0] * factors[1] * factors[2]
        return round(min(score, 1.0), 4)

    def detect_cycles(self, events: list[ActivityEvent]) -> list[dict]:
        """Detect cyclical patterns such as A->B->C->A (stub: always empty)."""
        return []

    def _session_steps(
        self, events: list[ActivityEvent]
    ) -> list[tuple[str, datetime, datetime]]:
        """(app, first-seen, last-seen) steps; consecutive same-app runs merge."""
        steps: list[tuple[str, datetime, datetime]] = []
        for event in events:
            name = _app_name(event)
            if steps and steps[-1][0] == name:
                steps[-1] = (name, steps[-1][1], event.timestamp)
            else:
                steps.append((name, event.timestamp, event.timestamp))
        return steps

    def _pattern_bounds(
        self,
        pattern: list[str],
        session_steps: list[list[tuple[str, datetime, datetime]]],
    ) -> tuple[datetime | None, datetime | None]:
        """First and last timestamps across all occurrences of the pattern."""
        first_seen: datetime | None = None
        last_seen: datetime | None = None
        size = len(pattern)
        for steps in session_steps:
            names = [name for name, _start, _end in steps]
            for start in range(len(names) - size + 1):
                if names[start : start + size] != pattern:
                    continue
                candidate_first = steps[start][1]
                candidate_last = steps[start + size - 1][2]
                if first_seen is None or candidate_first < first_seen:
                    first_seen = candidate_first
                if last_seen is None or candidate_last > last_seen:
                    last_seen = candidate_last
        return first_seen, last_seen
