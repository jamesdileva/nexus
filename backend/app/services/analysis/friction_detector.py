"""FrictionDetector: flags friction signals in activity events."""

from __future__ import annotations

from collections import Counter, defaultdict
from datetime import date, datetime, timedelta, timezone
from typing import Optional

from app.db.models import ActivityEvent

SWITCHES_PER_HOUR_THRESHOLD = 10
SWITCHES_HIGH_SEVERITY_THRESHOLD = 20
SWITCHES_LOW_SEVERITY_FLOOR = 5
REPEATED_SEQUENCE_DAILY_THRESHOLD = 5
MANUAL_PROCESS_MORNING_DAYS = 3
ABANDONED_TAB_HOURS = 48
ABANDONED_TAB_HIGH_COUNT = 5

# Severity weights used to aggregate friction signals into one score.
FRICTION_WEIGHTS = {"low": 0.05, "medium": 0.15, "high": 0.35}

# Each hint links a signal type to an opportunity template
# (Implementation Guide Section 11.1).
RECOMMENDATION_HINTS = {
    "excessive_switching": (
        "Batch similar tasks into dedicated blocks "
        "(opportunity template: Context Switch Minimizer)"
    ),
    "repeated_actions": (
        "Automate this repeated app sequence "
        "(opportunity template: Daily Startup Automator)"
    ),
    "manual_process": (
        "Script or schedule this manual setup routine "
        "(opportunity template: Workflow Automation)"
    ),
    "abandoned_tabs": (
        "Review and close stale tabs weekly "
        "(opportunity template: Tab Manager)"
    ),
}


def _utcnow() -> datetime:
    """Current UTC time as a naive datetime."""
    return datetime.now(timezone.utc).replace(tzinfo=None)


class FrictionDetector:
    """Detects friction signals from chronologically ordered activity events.

    Signal types:
    - excessive_switching: more than SWITCHES_PER_HOUR_THRESHOLD distinct
      app transitions within one clock hour.
    - repeated_actions: an application pair occurs more than
      REPEATED_SEQUENCE_DAILY_THRESHOLD times per day.
    - manual_process: apps opened before noon on MANUAL_PROCESS_MORNING_DAYS
      or more separate mornings (a manual setup routine).
    - abandoned_tabs: single-visit URLs untouched for over ABANDONED_TAB_HOURS.
    """

    def detect(
        self, events: list[ActivityEvent], now: Optional[datetime] = None
    ) -> list[dict]:
        """Return all friction signals found in the given events."""
        ordered = sorted(events, key=lambda event: event.timestamp)
        moment = now or _utcnow()
        signals = self.detect_excessive_switching(ordered)
        signals += self.detect_repeated_actions(ordered)
        signals += self.detect_manual_processes(ordered)
        signals += self.detect_abandoned_tabs(ordered, moment)
        return signals

    @staticmethod
    def _signal(
        kind: str, count: int, threshold: int, context: str, severity: str
    ) -> dict:
        """Build one normalized friction signal record."""
        return {
            "type": kind,
            "severity": severity,
            "count": count,
            "context": context,
            "threshold": threshold,
            "recommendation_hint": RECOMMENDATION_HINTS.get(kind, ""),
        }

    @staticmethod
    def _severity(count: float, threshold: float) -> str:
        """High once a signal doubles its threshold; otherwise medium."""
        return "high" if count >= threshold * 2 else "medium"

    @staticmethod
    def switching_severity(switches: float) -> str:
        """Band switches-per-hour into low (5-10), medium (11-20), high (>20).

        detect_excessive_switching only flags hours above
        SWITCHES_PER_HOUR_THRESHOLD (>10), so detection emits medium/high
        only; the low band is reserved headroom below the detection gate
        (locked by test_detect_never_emits_low_severity).
        """
        if switches > SWITCHES_HIGH_SEVERITY_THRESHOLD:
            return "high"
        if switches > SWITCHES_PER_HOUR_THRESHOLD:
            return "medium"
        return "low"

    @staticmethod
    def calculate_friction_score(signals: list[dict]) -> float:
        """Weighted sum of signal severities, capped to the 0.0-1.0 range."""
        score = sum(
            FRICTION_WEIGHTS.get(signal.get("severity"), 0.0) for signal in signals
        )
        return round(min(score, 1.0), 2)

    def detect_excessive_switching(
        self, ordered: list[ActivityEvent]
    ) -> list[dict]:
        """Flag hours with more app switches than the threshold allows."""
        buckets: dict[tuple[date, int], list[str]] = defaultdict(list)
        for event in ordered:
            key = (event.timestamp.date(), event.timestamp.hour)
            apps = buckets[key]
            if not apps or apps[-1] != event.application:
                apps.append(event.application)
        signals: list[dict] = []
        for (day, hour), apps in sorted(buckets.items()):
            switches = len(apps) - 1
            if switches > SWITCHES_PER_HOUR_THRESHOLD:
                signals.append(
                    self._signal(
                        "excessive_switching",
                        switches,
                        SWITCHES_PER_HOUR_THRESHOLD,
                        f"{switches} app switches during {day.isoformat()} {hour:02d}:00",
                        self.switching_severity(switches),
                    )
                )
        return signals

    def detect_repeated_actions(self, ordered: list[ActivityEvent]) -> list[dict]:
        """Flag same-day app pairs that repeat beyond the threshold."""
        by_day: dict[date, Counter] = defaultdict(Counter)
        for previous, current in zip(ordered, ordered[1:]):
            if previous.timestamp.date() != current.timestamp.date():
                continue
            if previous.application == current.application:
                continue
            pair = (previous.application, current.application)
            by_day[current.timestamp.date()][pair] += 1
        signals: list[dict] = []
        for day, counter in sorted(by_day.items()):
            for (first, second), count in counter.items():
                if count > REPEATED_SEQUENCE_DAILY_THRESHOLD:
                    signals.append(
                        self._signal(
                            "repeated_actions",
                            count,
                            REPEATED_SEQUENCE_DAILY_THRESHOLD,
                            f"'{first}' -> '{second}' repeated {count} times "
                            f"on {day.isoformat()}",
                            self._severity(count, REPEATED_SEQUENCE_DAILY_THRESHOLD),
                        )
                    )
        return signals

    def detect_manual_processes(self, ordered: list[ActivityEvent]) -> list[dict]:
        """Flag apps opened before noon on several distinct mornings."""
        mornings: dict[str, set[date]] = defaultdict(set)
        seen_per_day: dict[date, set[str]] = defaultdict(set)
        for event in ordered:
            if event.timestamp.hour >= 12:
                continue
            day = event.timestamp.date()
            if event.application not in seen_per_day[day]:
                seen_per_day[day].add(event.application)
                mornings[event.application].add(day)
        qualifying = {
            app: days
            for app, days in mornings.items()
            if len(days) >= MANUAL_PROCESS_MORNING_DAYS
        }
        if not qualifying:
            return []
        apps = ", ".join(sorted(qualifying))
        top_count = max(len(days) for days in qualifying.values())
        return [
            self._signal(
                "manual_process",
                top_count,
                MANUAL_PROCESS_MORNING_DAYS,
                f"{apps} opened before noon on {top_count} separate mornings",
                self._severity(top_count, MANUAL_PROCESS_MORNING_DAYS),
            )
        ]

    def detect_abandoned_tabs(
        self, ordered: list[ActivityEvent], now: datetime
    ) -> list[dict]:
        """Flag single-visit URLs not touched for over ABANDONED_TAB_HOURS.

        Stub pending the browser intelligence phase; works from recorded
        browser_visit events only.
        """
        visits: dict[str, list[datetime]] = defaultdict(list)
        for event in ordered:
            if event.event_type == "browser_visit" and event.url:
                visits[event.url].append(event.timestamp)
        stale = [
            url
            for url, stamps in visits.items()
            if len(stamps) == 1
            and now - stamps[0] > timedelta(hours=ABANDONED_TAB_HOURS)
        ]
        if not stale:
            return []
        preview = ", ".join(sorted(stale)[:3])
        severity = (
            "high" if len(stale) >= ABANDONED_TAB_HIGH_COUNT else "medium"
        )
        return [
            self._signal(
                "abandoned_tabs",
                len(stale),
                ABANDONED_TAB_HOURS,
                f"{len(stale)} URL(s) unvisited for over {ABANDONED_TAB_HOURS}h, "
                f"e.g. {preview}",
                severity,
            )
        ]
