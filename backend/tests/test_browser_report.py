"""Sprint 19 tests: BrowserReportService and browser sections in reports."""

from datetime import date, datetime
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient
from sqlmodel import Session, select

from app.db.connection import get_session
from app.db.models import BrowserEvent, ReportCache, User
from app.main import app
from app.repositories.activity import ActivityEventCreate, ActivityRepository
from app.services.reporting import DailyReportService
from app.services.reporting.browser_report import BrowserReportService

TEST_CATEGORIES = {
    "domains": {"github.com": "development", "news.com": "news"},
    "keywords": {"dev": ["python", "rust"], "travel": ["flights"]},
}


def _ts(day: int, hour: int, minute: int = 0) -> datetime:
    return datetime(2024, 1, day, hour, minute)


def _visit(
    session,
    timestamp: datetime,
    domain: str = "example.com",
    duration_ms=None,
    search_query=None,
    is_bookmark=False,
    user_id="u-1",
) -> None:
    """Persist one browser visit (activity event + linked metadata row)."""
    repo = ActivityRepository(session)
    url = f"https://{domain}/page"
    event = repo.create_event(
        ActivityEventCreate(
            user_id=user_id,
            event_type="browser_visit",
            application="chrome.exe",
            url=url,
            domain=domain,
            timestamp=timestamp,
        )
    )
    session.add(
        BrowserEvent(
            id=str(uuid4()),
            activity_event_id=event.id,
            url=url,
            domain=domain,
            visit_duration_ms=duration_ms,
            search_query=search_query,
            is_bookmark=is_bookmark,
            timestamp=timestamp,
        )
    )
    session.commit()


@pytest.fixture(name="user")
def fixture_user(session) -> User:
    user = User(id="u-1", name="Tester")
    session.add(user)
    session.commit()
    session.refresh(user)
    return user


@pytest.fixture(name="service")
def fixture_service(session):
    return BrowserReportService(session, categories=TEST_CATEGORIES)


class TestGetDailyBrowserReport:
    def test_full_daily_contents(self, session, service, user):
        _visit(session, _ts(15, 9), "github.com", 4000)
        _visit(session, _ts(15, 9, 30), "github.com", 1000)
        _visit(
            session, _ts(15, 10), "news.com", 2500, search_query="python tutorials"
        )
        _visit(
            session,
            _ts(15, 11),
            "shop.io",
            500,
            search_query="cheap flights",
            is_bookmark=True,
        )
        # Outside the day: excluded.
        _visit(session, _ts(14, 23), "outside.com", 9000)

        report = service.get_daily_browser_report("u-1", date(2024, 1, 15))

        assert report["date"] == "2024-01-15"
        assert report["total_browsing_ms"] == 8000
        assert report["visit_count"] == 4
        assert report["bookmark_count"] == 1
        assert report["top_domains"] == [
            {"domain": "github.com", "visits": 2, "duration_ms": 5000},
            {"domain": "news.com", "visits": 1, "duration_ms": 2500},
            {"domain": "shop.io", "visits": 1, "duration_ms": 500},
        ]
        assert report["search_categories"] == [
            {"category": "dev", "count": 1},
            {"category": "travel", "count": 1},
        ]

    def test_empty_day_is_zeroed(self, service, user):
        report = service.get_daily_browser_report("u-1", date(2024, 2, 1))

        assert report == {
            "date": "2024-02-01",
            "total_browsing_ms": 0,
            "visit_count": 0,
            "bookmark_count": 0,
            "top_domains": [],
            "search_categories": [],
        }

    def test_top_domains_limited_to_five_by_duration_then_name(self, session, service, user):
        _visit(session, _ts(15, 9), "b.com", 100)
        _visit(session, _ts(15, 9, 1), "a.com", 100)
        _visit(session, _ts(15, 9, 2), "d.com", 300)
        _visit(session, _ts(15, 9, 3), "c.com", 200)
        _visit(session, _ts(15, 9, 4), "e.com", 50)
        _visit(session, _ts(15, 9, 5), "f.com", 40)

        report = service.get_daily_browser_report("u-1", date(2024, 1, 15))

        assert [entry["domain"] for entry in report["top_domains"]] == [
            "d.com",
            "c.com",
            "a.com",
            "b.com",
            "e.com",
        ]
        assert sum(entry["duration_ms"] for entry in report["top_domains"]) == 750

    def test_other_users_excluded(self, session, service, user):
        session.add(User(id="u-2", name="Other"))
        session.commit()
        _visit(session, _ts(15, 9), "other.org", 5000, user_id="u-2")

        report = service.get_daily_browser_report("u-1", date(2024, 1, 15))

        assert report["visit_count"] == 0
        assert report["total_browsing_ms"] == 0


class TestGetWeeklyBrowserReport:
    def test_weekly_aggregates_seven_days_with_trend(self, session, service, user):
        _visit(session, _ts(8, 10), "github.com", 1000, search_query="python")
        _visit(session, _ts(10, 12), "news.com", 2000)
        _visit(session, _ts(10, 12, 30), "news.com", 3000, is_bookmark=True)
        _visit(session, _ts(14, 15), "shop.io", 400)
        # Before and after the window: excluded.
        _visit(session, _ts(7, 9), "outside.com", 9999)
        _visit(session, _ts(15, 9), "outside.com", 9999)

        report = service.get_weekly_browser_report("u-1", date(2024, 1, 8))

        assert report["start_date"] == "2024-01-08"
        assert report["end_date"] == "2024-01-14"
        assert report["total_browsing_ms"] == 6400
        assert report["visit_count"] == 4
        assert report["bookmark_count"] == 1
        assert report["search_categories"] == [{"category": "dev", "count": 1}]
        assert [(d["date"], d["duration_ms"]) for d in report["daily_totals"]] == [
            ("2024-01-08", 1000),
            ("2024-01-09", 0),
            ("2024-01-10", 5000),
            ("2024-01-11", 0),
            ("2024-01-12", 0),
            ("2024-01-13", 0),
            ("2024-01-14", 400),
        ]

    def test_empty_window_is_zeroed_with_full_trend(self, service, user):
        report = service.get_weekly_browser_report("u-1", date(2024, 2, 5))

        assert report["total_browsing_ms"] == 0
        assert report["visit_count"] == 0
        assert report["top_domains"] == []
        assert len(report["daily_totals"]) == 7
        assert all(d["duration_ms"] == 0 for d in report["daily_totals"])


class TestReportsIncludeBrowserSection:
    def test_daily_report_carries_browser_section(self, session, user):
        _visit(session, _ts(15, 9), "github.com", 1200)

        report = DailyReportService(
            session,
            today=date(2024, 1, 16),
            browser_service=BrowserReportService(session, categories=TEST_CATEGORIES),
        ).generate_daily_report("u-1", date(2024, 1, 15))

        # Activity side is untouched by browser metadata (duration lives on
        # browser_events); the report merges both views.
        assert report["total_duration_ms"] == 0
        assert report["browser"]["total_browsing_ms"] == 1200
        assert report["browser"]["top_domains"] == [
            {"domain": "github.com", "visits": 1, "duration_ms": 1200}
        ]

    def test_weekly_report_carries_browser_trends(self, session, user):
        _visit(session, _ts(8, 10), "news.com", 700)

        report = DailyReportService(
            session,
            today=date(2024, 1, 16),
            browser_service=BrowserReportService(session, categories=TEST_CATEGORIES),
        ).generate_weekly_report("u-1", date(2024, 1, 8))

        assert report["browser"]["total_browsing_ms"] == 700
        assert [d["duration_ms"] for d in report["browser"]["daily_totals"]] == [
            700,
            0,
            0,
            0,
            0,
            0,
            0,
        ]

    def test_completed_day_cache_freezes_browser_section(self, session, user):
        service = DailyReportService(
            session,
            today=date(2024, 1, 16),
            browser_service=BrowserReportService(session, categories=TEST_CATEGORIES),
        )
        _visit(session, _ts(15, 9), "github.com", 1000)

        first = service.generate_daily_report("u-1", date(2024, 1, 15))

        # Late-arriving browser data must not mutate the frozen report.
        _visit(session, _ts(15, 20), "late.com", 5000)
        second = service.generate_daily_report("u-1", date(2024, 1, 15))

        assert first["browser"]["total_browsing_ms"] == 1000
        assert second["browser"]["total_browsing_ms"] == 1000
        row = session.exec(select(ReportCache)).one()
        assert row.payload["browser"]["visit_count"] == 1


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


class TestBrowserReportEndpointShape:
    def test_daily_report_response_includes_browser_section(self, onboarded_client):
        response = onboarded_client.get(
            "/api/v1/activity/report", params={"date": "2024-01-15"}
        )

        assert response.status_code == 200
        browser = response.json()["browser"]
        assert browser == {
            "total_browsing_ms": 0,
            "visit_count": 0,
            "bookmark_count": 0,
            "top_domains": [],
            "search_categories": [],
        }

    def test_weekly_report_response_includes_browser_trend(self, onboarded_client):
        response = onboarded_client.get(
            "/api/v1/activity/weekly", params={"start": "2024-01-08"}
        )

        assert response.status_code == 200
        browser = response.json()["browser"]
        assert browser["total_browsing_ms"] == 0
        assert len(browser["daily_totals"]) == 7
