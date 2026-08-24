"""Sprint 7 tests: ProcessingService aggregation, categorization, sessions."""

from datetime import datetime, timedelta, timezone

import pytest

from app.db.models import ActivityEvent, User
from app.repositories.activity import ActivityEventCreate, ActivityRepository
from app.services.processing import ProcessingService, categorize


def _utcnow() -> datetime:
    return datetime.now(timezone.utc).replace(tzinfo=None)


@pytest.fixture(name="user")
def fixture_user(session) -> User:
    user = User(id="u-1", name="Tester")
    session.add(user)
    session.commit()
    session.refresh(user)
    return user


def _make_event(user_id: str, **overrides) -> ActivityEventCreate:
    payload = {
        "user_id": user_id,
        "event_type": "app_focus",
        "application": "code.exe",
        "duration_ms": 1000,
        "timestamp": _utcnow(),
    }
    payload.update(overrides)
    return ActivityEventCreate(**payload)


def _event(timestamp: datetime, application: str = "code.exe") -> ActivityEvent:
    return ActivityEvent(
        id=f"e-{timestamp.isoformat()}-{application}",
        user_id="u-1",
        event_type="app_focus",
        application=application,
        duration_ms=1000,
        timestamp=timestamp,
    )


class TestCategorize:
    def test_known_app_maps_to_category(self):
        assert categorize("code.exe") == "Development"
        assert categorize("chrome.exe") == "Browsing"
        assert categorize("slack.exe") == "Communication"

    def test_case_and_path_insensitive(self):
        assert categorize("Code.EXE") == "Development"
        assert categorize(r"C:\Program Files\Google\Chrome\Application\chrome.exe") == (
            "Browsing"
        )

    def test_unknown_app_defaults_to_other(self):
        assert categorize("mystery.exe") == "Other"


class TestDetectSessions:
    def test_events_within_gap_form_one_session(self):
        start = _utcnow()
        events = [
            _event(start),
            _event(start + timedelta(minutes=10)),
            _event(start + timedelta(minutes=40)),
        ]
        sessions = ProcessingService.detect_sessions(events)
        assert len(sessions) == 1
        assert len(sessions[0]) == 3

    def test_gap_over_30_minutes_splits_sessions(self):
        start = _utcnow()
        events = [
            _event(start),
            _event(start + timedelta(minutes=5)),
            _event(start + timedelta(minutes=5 + 31)),
            _event(start + timedelta(minutes=5 + 31 + 2)),
        ]
        sessions = ProcessingService.detect_sessions(events)
        assert len(sessions) == 2
        assert [len(s) for s in sessions] == [2, 2]

    def test_exactly_30_minutes_does_not_split(self):
        start = _utcnow()
        events = [_event(start), _event(start + timedelta(minutes=30))]
        sessions = ProcessingService.detect_sessions(events)
        assert len(sessions) == 1

    def test_unsorted_input_is_ordered(self):
        start = _utcnow()
        events = [
            _event(start + timedelta(hours=2)),
            _event(start),
            _event(start - timedelta(hours=1)),
        ]
        sessions = ProcessingService.detect_sessions(events)
        timestamps = [event.timestamp for event in sessions[0]]
        assert timestamps == sorted(timestamps)

    def test_empty_input(self):
        assert ProcessingService.detect_sessions([]) == []


class TestProcessingService:
    def test_get_today_summary_aggregates_by_application(self, session, user):
        now = _utcnow()
        yesterday = now - timedelta(days=1)
        repo = ActivityRepository(session)
        repo.bulk_create(
            [
                _make_event("u-1", application="code.exe", duration_ms=2000, timestamp=now),
                _make_event("u-1", application="code.exe", duration_ms=1000, timestamp=now),
                _make_event("u-1", application="chrome.exe", duration_ms=500, timestamp=now),
                # Yesterday's events must be excluded from today's summary.
                _make_event("u-1", application="code.exe", duration_ms=9999, timestamp=yesterday),
            ]
        )

        summary = ProcessingService(session).get_today_summary("u-1")
        assert summary == {"code.exe": 3000, "chrome.exe": 500}

    def test_get_history_returns_daily_totals_and_hourly_pattern(self, session, user):
        base = _utcnow().replace(hour=9, minute=0, second=0, microsecond=0)
        repo = ActivityRepository(session)
        repo.bulk_create(
            [
                _make_event("u-1", duration_ms=1500, timestamp=base),
                _make_event("u-1", duration_ms=2500, timestamp=base.replace(hour=14)),
                _make_event(
                    "u-1",
                    application="chrome.exe",
                    duration_ms=4000,
                    timestamp=base - timedelta(days=1),
                ),
                # Outside the 7-day window.
                _make_event(
                    "u-1", duration_ms=99999, timestamp=base - timedelta(days=8)
                ),
            ]
        )

        history = ProcessingService(session).get_history("u-1", days=7)

        # Hourly buckets aggregate across all days in the window.
        hourly = {int(hour): total for hour, total in history["hourly"].items()}
        assert hourly[9] == 1500 + 4000
        assert hourly[14] == 2500
        today_key = base.date().isoformat()
        yesterday_key = (base - timedelta(days=1)).date().isoformat()
        assert history["daily"][today_key] == 1500 + 2500
        assert history["daily"][yesterday_key] == 4000
        assert sum(history["daily"].values()) == 8000

    def test_history_daily_keys_are_iso_dates(self, session, user):
        base = _utcnow().replace(hour=9, minute=0, second=0, microsecond=0)
        repo = ActivityRepository(session)
        repo.bulk_create([_make_event("u-1", duration_ms=1500, timestamp=base)])

        history = ProcessingService(session).get_history("u-1", days=7)
        assert list(history["daily"].keys()) == [base.date().isoformat()]
        assert history["daily"][base.date().isoformat()] == 1500

    def test_get_app_breakdown_categories_percentages_order(self, session, user):
        now = _utcnow()
        repo = ActivityRepository(session)
        repo.bulk_create(
            [
                _make_event("u-1", application="code.exe", duration_ms=7000, timestamp=now),
                _make_event("u-1", application="chrome.exe", duration_ms=2000, timestamp=now),
                _make_event("u-1", application="mystery.exe", duration_ms=1000, timestamp=now),
            ]
        )

        breakdown = ProcessingService(session).get_app_breakdown("u-1", days=7)

        assert [row["application"] for row in breakdown] == [
            "code.exe",
            "chrome.exe",
            "mystery.exe",
        ]
        by_app = {row["application"]: row for row in breakdown}
        assert by_app["code.exe"]["category"] == "Development"
        assert by_app["chrome.exe"]["category"] == "Browsing"
        assert by_app["mystery.exe"]["category"] == "Other"
        assert by_app["code.exe"]["percentage"] == 70.0
        assert round(sum(row["percentage"] for row in breakdown), 2) == 100.0
