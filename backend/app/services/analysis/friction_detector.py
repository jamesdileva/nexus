"""FrictionDetector: flags friction signals in activity events."""

from __future__ import annotations

from collections import Counter, defaultdict
from datetime import date, datetime, timedelta, timezone
from typing import Optional

from app.db.models import ActivityEvent

SWITCHES_PER_HOUR_THRESHOLD = 10
REPEATED_SEQUENCE_DAILY_THRESHOLD = 5
MANUAL_PROCESS_MORNING_DAYS = 3
ABANDONED_TAB_HOURS = 48
ABANDONED_TAB_HIGH_COUNT = 5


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
        signals = self._detect_excessive_switching(ordered)
        signals += self._detect_repeated_actions(ordered)
        signals += self._detect_manual_process(ordered)
        signals += self._detect_abandoned_tabs(ordered, moment)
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
        }

    @staticmethod
    def _severity(count: float, threshold: float) -> str:
        """High once a signal doubles its threshold; otherwise medium."""
        return "high" if count >= threshold * 2 else "medium"

    def _detect_excessive_switching(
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
                        self._severity(switches, SWITCHES_PER_HOUR_THRESHOLD),
                    )
                )
        return signals

    def _detect_repeated_actions(self, ordered: list[ActivityEvent]) -> list[dict]:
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

    def _detect_manual_process(self, ordered: list[ActivityEvent]) -> list[dict]:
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

    def _detect_abandoned_tabs(
        self, ordered: list[ActivityEvent], now: datetime
    ) -> list[dict]:
        """Flag single-visit URLs not touched for over ABANDONED_TAB_HOURS."""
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
