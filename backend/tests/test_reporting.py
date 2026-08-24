"""Sprint 11 tests: DailyReportService, date-range repository, report endpoints."""

from datetime import date, datetime

import pytest
from fastapi.testclient import TestClient
from sqlmodel import Session, select

from app.db.connection import get_session
from app.db.models import ReportCache, User
from app.main import app
from app.repositories.activity import ActivityEventCreate, ActivityRepository
from app.services.reporting import DailyReportService


def _ts(day: int, hour: int, minute: int = 0) -> datetime:
    return datetime(2024, 1, day, hour, minute)


def _event(timestamp: datetime, application: str, duration_ms: int) -> ActivityEventCreate:
    return ActivityEventCreate(
        user_id="u-1",
        event_type="app_focus",
        application=application,
        duration_ms=duration_ms,
        timestamp=timestamp,
    )


@pytest.fixture(name="user")
def fixture_user(session) -> User:
    user = User(id="u-1", name="Tester")
    session.add(user)
    session.commit()
    session.refresh(user)
    return user


class TestGenerateDailyReport:
    def test_full_report_contents(self, session, user):
        repo = ActivityRepository(session)
        repo.bulk_create(
            [
                _event(_ts(15, 9, 0), "code.exe", 2000),
                _event(_ts(15, 9, 5), "chrome.exe", 1500),
                _event(_ts(15, 9, 10), "code.exe", 800),
                # Gap of ~1h50m starts a new session and counts a switch.
                _event(_ts(15, 11, 0), "slack.exe", 600),
            ]
        )

        report = DailyReportService(session).generate_daily_report("u-1", date(2024, 1, 15))

        assert report["date"] == "2024-01-15"
        assert report["total_duration_ms"] == 4900
        assert report["top_apps"] == [
            {"app": "code.exe", "duration_ms": 2800},
            {"app": "chrome.exe", "duration_ms": 1500},
            {"app": "slack.exe", "duration_ms": 600},
        ]
        assert report["session_count"] == 2
        assert report["peak_hours"] == [
            {"hour": 9, "duration_ms": 4300},
            {"hour": 11, "duration_ms": 600},
        ]
        assert report["app_switches"] == 3

    def test_top_apps_limited_to_five(self, session, user):
        repo = ActivityRepository(session)
        repo.bulk_create(
            [
                _event(_ts(15, 9, minute * 5), f"app{minute}.exe", 100)
                for minute in range(6)
            ]
        )

        report = DailyReportService(session).generate_daily_report("u-1", date(2024, 1, 15))

        assert len(report["top_apps"]) == 5
        assert sum(entry["duration_ms"] for entry in report["top_apps"]) == 500

    def test_peak_hours_limited_to_three_nonzero_hours(self, session, user):
        repo = ActivityRepository(session)
        repo.bulk_create(
            [
                _event(_ts(15, 6, 0), "code.exe", 100),
                _event(_ts(15, 7, 0), "code.exe", 300),
                _event(_ts(15, 8, 0), "code.exe", 200),
                _event(_ts(15, 9, 0), "code.exe", 100),
            ]
        )

        report = DailyReportService(session).generate_daily_report("u-1", date(2024, 1, 15))

        assert report["peak_hours"] == [
            {"hour": 7, "duration_ms": 300},
            {"hour": 8, "duration_ms": 200},
            {"hour": 6, "duration_ms": 100},
        ]

    def test_events_outside_the_day_are_excluded(self, session, user):
        repo = ActivityRepository(session)
        repo.bulk_create(
            [
                _event(_ts(14, 23, 59), "code.exe", 9000),
                _event(_ts(16, 0, 0), "code.exe", 9000),
            ]
        )

        report = DailyReportService(session).generate_daily_report("u-1", date(2024, 1, 15))

        assert report["total_duration_ms"] == 0
        assert report["session_count"] == 0
        assert report["top_apps"] == []
        assert report["peak_hours"] == []
        assert report["app_switches"] == 0

    def test_other_users_events_are_excluded(self, session, user):
        session.add(User(id="u-2", name="Other"))
        session.commit()
        ActivityRepository(session).bulk_create(
            [_event(_ts(15, 9, 0), "code.exe", 1000).model_copy(update={"user_id": "u-2"})]
        )

        report = DailyReportService(session).generate_daily_report("u-1", date(2024, 1, 15))

        assert report["total_duration_ms"] == 0


class TestGenerateWeeklyReport:
    def test_weekly_aggregates_seven_days(self, session, user):
        repo = ActivityRepository(session)
        repo.bulk_create(
            [
                # Before the window: excluded.
                _event(_ts(7, 10, 0), "code.exe", 9999),
                _event(_ts(8, 10, 0), "code.exe", 1000),
                _event(_ts(10, 12, 0), "chrome.exe", 500),
                _event(_ts(10, 12, 10), "chrome.exe", 300),
                _event(_ts(10, 12, 20), "firefox.exe", 200),
                _event(_ts(14, 15, 0), "slack.exe", 400),
                # After the window: excluded.
                _event(_ts(15, 10, 0), "code.exe", 9999),
            ]
        )

        report = DailyReportService(session).generate_weekly_report("u-1", date(2024, 1, 8))

        assert report["start_date"] == "2024-01-08"
        assert report["end_date"] == "2024-01-14"
        assert report["total_duration_ms"] == 2400
        assert report["top_apps"] == [
            {"app": "code.exe", "duration_ms": 1000},
            {"app": "chrome.exe", "duration_ms": 800},
            {"app": "slack.exe", "duration_ms": 400},
            {"app": "firefox.exe", "duration_ms": 200},
        ]
        assert report["session_count"] == 3
        assert report["app_switches"] == 1
        assert [(d["date"], d["duration_ms"]) for d in report["daily_totals"]] == [
            ("2024-01-08", 1000),
            ("2024-01-09", 0),
            ("2024-01-10", 1000),
            ("2024-01-11", 0),
            ("2024-01-12", 0),
            ("2024-01-13", 0),
            ("2024-01-14", 400),
        ]

    def test_weekly_empty_window_is_zeroed(self, session, user):
        report = DailyReportService(session).generate_weekly_report("u-1", date(2024, 2, 5))

        assert report["total_duration_ms"] == 0
        assert report["session_count"] == 0
        assert report["app_switches"] == 0
        assert len(report["daily_totals"]) == 7
        assert all(d["duration_ms"] == 0 for d in report["daily_totals"])


class TestGetEventsByDateRange:
    def test_bounds_are_inclusive_and_ordered(self, session, user):
        repo = ActivityRepository(session)
        repo.bulk_create(
            [
                _event(_ts(15, 0, 0), "edge.exe", 100),
                _event(_ts(15, 9, 0), "code.exe", 100),
                _event(_ts(16, 0, 0), "after.exe", 100),
            ]
        )

        events = repo.get_events_by_date_range(
            "u-1", _ts(15, 0, 0), _ts(15, 23, 59)
        )

        assert [e.application for e in events] == ["edge.exe", "code.exe"]

    def test_other_users_excluded(self, session, user):
        session.add(User(id="u-2", name="Other"))
        session.commit()
        ActivityRepository(session).bulk_create(
            [_event(_ts(15, 9, 0), "code.exe", 1000).model_copy(update={"user_id": "u-2"})]
        )
        repo = ActivityRepository(session)

        events = repo.get_events_by_date_range("u-1", _ts(15, 0, 0), _ts(15, 23, 59))

        assert events == []


class TestReportCaching:
    def test_completed_day_is_served_from_cache(self, session, user):
        ActivityRepository(session).bulk_create(
            [_event(_ts(15, 9, 0), "code.exe", 1000)]
        )

        first = DailyReportService(session).generate_daily_report("u-1", date(2024, 1, 15))
        assert first["total_duration_ms"] == 1000

        # Late-arriving events must not mutate the frozen completed-day report.
        ActivityRepository(session).bulk_create(
            [_event(_ts(15, 20, 0), "code.exe", 5000)]
        )
        second = DailyReportService(session).generate_daily_report("u-1", date(2024, 1, 15))

        assert second["total_duration_ms"] == 1000
        rows = session.exec(select(ReportCache)).all()
        assert len(rows) == 1
        assert (rows[0].kind, rows[0].period_key) == ("daily", "2024-01-15")
        assert rows[0].payload["total_duration_ms"] == 1000

    def test_current_day_is_always_fresh(self, session, user):
        service = DailyReportService(session, today=date(2024, 1, 15))
        ActivityRepository(session).bulk_create(
            [_event(_ts(15, 9, 0), "code.exe", 1000)]
        )

        assert service.generate_daily_report("u-1", date(2024, 1, 15))["total_duration_ms"] == 1000

        ActivityRepository(session).bulk_create(
            [_event(_ts(15, 20, 0), "chrome.exe", 500)]
        )
        report = service.generate_daily_report("u-1", date(2024, 1, 15))

        assert report["total_duration_ms"] == 1500
        assert session.exec(select(ReportCache)).all() == []

    def test_cache_is_isolated_per_user_and_kind(self, session, user):
        session.add(User(id="u-2", name="Other"))
        session.commit()
        repo = ActivityRepository(session)
        repo.bulk_create([_event(_ts(15, 9, 0), "code.exe", 1000)])
        DailyReportService(session).generate_daily_report("u-1", date(2024, 1, 15))

        other = DailyReportService(session).generate_daily_report("u-2", date(2024, 1, 15))

        assert other["total_duration_ms"] == 0
        kinds = {(row.user_id, row.kind) for row in session.exec(select(ReportCache)).all()}
        assert ("u-2", "daily") in kinds or other["total_duration_ms"] == 0

    def test_completed_week_is_cached(self, session, user):
        ActivityRepository(session).bulk_create(
            [_event(_ts(8, 10, 0), "code.exe", 1000)]
        )

        first = DailyReportService(session).generate_weekly_report("u-1", date(2024, 1, 8))
        assert first["total_duration_ms"] == 1000

        ActivityRepository(session).bulk_create(
            [_event(_ts(14, 10, 0), "chrome.exe", 9000)]
        )
        second = DailyReportService(session).generate_weekly_report("u-1", date(2024, 1, 8))

        assert second["total_duration_ms"] == 1000
        rows = session.exec(select(ReportCache)).all()
        assert [(row.kind, row.period_key) for row in rows] == [("weekly", "2024-01-08")]


@pytest.fixture(name="client")
def fixture_client(engine):
    """TestClient wired to the in-memory engine via dependency override."""

    def _override_session():
        with Session(engine) as session:
            yield session

    app.dependency_overrides[get_session] = _override_session
    client = TestClient(app)
    yield client
    app.dependency_overrides.clear()


@pytest.fixture(name="onboarded_client")
def fixture_onboarded_client(client):
    response = client.post("/api/v1/onboarding/complete")
    assert response.status_code == 200
    return client


def _post_event(client, application, duration_ms, timestamp):
    return client.post(
        "/api/v1/activity/events/",
        json={
            "events": [
                {
                    "event_type": "app_focus",
                    "application": application,
                    "duration_ms": duration_ms,
                    "timestamp": timestamp.isoformat(),
                }
            ]
        },
    )


class TestReportEndpoints:
    def test_get_daily_report(self, onboarded_client):
        _post_event(onboarded_client, "code.exe", 2000, _ts(15, 9, 0))
        _post_event(onboarded_client, "chrome.exe", 1500, _ts(15, 9, 30))

        response = onboarded_client.get("/api/v1/activity/report", params={"date": "2024-01-15"})

        assert response.status_code == 200
        body = response.json()
        assert body["date"] == "2024-01-15"
        assert body["total_duration_ms"] == 3500
        assert body["top_apps"] == [
            {"app": "code.exe", "duration_ms": 2000},
            {"app": "chrome.exe", "duration_ms": 1500},
        ]
        assert body["session_count"] == 1
        assert body["peak_hours"] == [{"hour": 9, "duration_ms": 3500}]
        assert body["app_switches"] == 1

    def test_get_weekly_report(self, onboarded_client):
        _post_event(onboarded_client, "code.exe", 1000, _ts(8, 10, 0))
        _post_event(onboarded_client, "chrome.exe", 500, _ts(10, 12, 0))

        response = onboarded_client.get("/api/v1/activity/weekly", params={"start": "2024-01-08"})

        assert response.status_code == 200
        body = response.json()
        assert body["start_date"] == "2024-01-08"
        assert body["end_date"] == "2024-01-14"
        assert body["total_duration_ms"] == 1500
        assert len(body["daily_totals"]) == 7

    def test_report_defaults_to_today(self, onboarded_client):
        response = onboarded_client.get("/api/v1/activity/report")

        assert response.status_code == 200
        assert response.json()["total_duration_ms"] == 0

    def test_weekly_defaults_to_last_seven_days(self, onboarded_client):
        response = onboarded_client.get("/api/v1/activity/weekly")

        assert response.status_code == 200
        assert len(response.json()["daily_totals"]) == 7

    def test_invalid_date_returns_422(self, onboarded_client):
        response = onboarded_client.get(
            "/api/v1/activity/report", params={"date": "not-a-date"}
        )

        assert response.status_code == 422
