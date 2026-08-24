"""Tests for Sprint 16 browser intelligence collector and endpoints."""

import json
import sqlite3
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from sqlmodel import Session, select

from app.db.connection import get_session
from app.db.models import ActivityEvent, BrowserEvent, User
from app.main import app
from app.services.collector.browser_collector import (
    BrowserCollector,
    chrome_time_to_datetime,
    extract_domain,
    extract_search_query,
)


def _utcnow() -> datetime:
    return datetime.now(timezone.utc).replace(tzinfo=None)


def _chrome_ts(moment: datetime) -> int:
    utc_moment = moment.replace(tzinfo=timezone.utc)
    return int((utc_moment.timestamp() + 11644473600) * 1_000_000)


def _unix_us(moment: datetime) -> int:
    return int(moment.replace(tzinfo=timezone.utc).timestamp() * 1_000_000)


@pytest.fixture(name="user")
def fixture_user(session) -> User:
    user = User(id="u-1", name="Tester", onboarding_complete=True)
    session.add(user)
    session.commit()
    return user


@pytest.fixture(name="chromium_profile")
def fixture_chromium_profile(tmp_path: Path) -> Path:
    """Chromium layout: History SQLite + Bookmarks JSON."""
    profile = tmp_path / "Chrome" / "User Data" / "Default"
    profile.mkdir(parents=True)
    now = _utcnow()
    connection = sqlite3.connect(profile / "History")
    connection.execute(
        "CREATE TABLE urls (id INTEGER PRIMARY KEY, url TEXT, title TEXT, "
        "visit_count INTEGER, last_visit_time INTEGER)"
    )
    rows = [
        (
            "https://github.com/nexus/repo",
            "nexus repo",
            3,
            _chrome_ts(now - timedelta(hours=1)),
        ),
        (
            "https://www.google.com/search?q=python+docker+tutorial",
            "python docker - Google Search",
            1,
            _chrome_ts(now - timedelta(hours=2)),
        ),
        (
            "https://stackoverflow.com/questions/1",
            "sqlite question",
            1,
            _chrome_ts(now - timedelta(days=30)),
        ),
    ]
    connection.executemany(
        "INSERT INTO urls (url, title, visit_count, last_visit_time) VALUES (?,?,?,?)",
        rows,
    )
    connection.commit()
    connection.close()
    bookmarks = {
        "roots": {
            "bookmark_bar": {
                "children": [
                    {"type": "url", "name": "PyPI", "url": "https://pypi.org"},
                    {
                        "type": "folder",
                        "name": "docs",
                        "children": [
                            {
                                "type": "url",
                                "name": "MDN",
                                "url": "https://developer.mozilla.org",
                            }
                        ],
                    },
                    {
                        "type": "url",
                        "name": "nexus repo",
                        "url": "https://github.com/nexus/repo",
                    },
                ]
            },
            "other": {"type": "url", "name": "", "url": ""},
        }
    }
    (profile / "Bookmarks").write_text(json.dumps(bookmarks), encoding="utf-8")
    return profile


@pytest.fixture(name="firefox_profile")
def fixture_firefox_profile(tmp_path: Path) -> Path:
    """Firefox layout: places.sqlite with moz_places/moz_bookmarks."""
    profile = tmp_path / "Mozilla" / "Firefox" / "Profiles" / "abc.default"
    profile.mkdir(parents=True)
    now = _utcnow()
    connection = sqlite3.connect(profile / "places.sqlite")
    connection.execute(
        "CREATE TABLE moz_places (id INTEGER PRIMARY KEY, url TEXT, title TEXT, "
        "rev_host TEXT, visit_count INTEGER, last_visit_date INTEGER)"
    )
    connection.execute(
        "CREATE TABLE moz_bookmarks (id INTEGER PRIMARY KEY, fk INTEGER, "
        "type INTEGER, title TEXT)"
    )
    connection.execute(
        "INSERT INTO moz_places VALUES (1, ?, ?, ?, ?, ?)",
        (
            "https://wikipedia.org/Python",
            "Python - Wikipedia",
            "gro.aidnipiw",
            2,
            _unix_us(now - timedelta(hours=3)),
        ),
    )
    connection.execute(
        "INSERT INTO moz_places VALUES (2, ?, ?, ?, ?, ?)",
        ("https://arxiv.org/list", "arXiv listing", "gro.vixra", 1, None),
    )
    connection.execute("INSERT INTO moz_bookmarks VALUES (1, 1, 1, 'Wikipedia')")
    connection.commit()
    connection.close()
    return profile


@pytest.fixture(name="collector")
def fixture_collector(user: User, chromium_profile: Path) -> BrowserCollector:
    return BrowserCollector(user.id, profile_dirs=[chromium_profile])


class TestUrlHelpers:
    def test_extract_domain_strips_scheme_and_www(self) -> None:
        assert extract_domain("https://www.GitHub.com/x/y") == "github.com"

    @pytest.mark.parametrize(
        ("url", "expected"),
        [
            ("https://www.google.com/search?q=fastapi+test", "fastapi test"),
            ("https://www.bing.com/search?q=rust+lang", "rust lang"),
            ("https://duckduckgo.com/?q=sqlite+wal", "sqlite wal"),
            ("https://reddit.com/r/Python/search?q=pandas", "pandas"),
            ("https://www.youtube.com/results?search_query=pydantic", "pydantic"),
            ("https://example.com/page", None),
        ],
    )
    def test_extract_search_query(self, url: str, expected: str | None) -> None:
        assert extract_search_query(url) == expected

    def test_chrome_time_conversion(self) -> None:
        moment = _utcnow()
        converted = chrome_time_to_datetime(_chrome_ts(moment))
        assert abs((converted - moment).total_seconds()) < 1.0
        assert converted.tzinfo is None


class TestCategorization:
    def test_exact_domain_match(self, collector: BrowserCollector) -> None:
        assert collector.categorize_domain("https://github.com/a") == "Development"

    def test_subdomain_matches_base(self, collector: BrowserCollector) -> None:
        assert collector.categorize_domain("https://mail.google.com/u/0") == (
            "Communication"
        )

    def test_unknown_domain_is_none(self, collector: BrowserCollector) -> None:
        assert collector.categorize_domain("https://totally-unknown.example") is None

    def test_categorize_queries_groups_and_counts(
        self, collector: BrowserCollector
    ) -> None:
        counts = collector.categorize_queries(
            ["python tutorial", "docker compose", "best laptop deal", "asdf"]
        )
        assert counts == {
            "Development": 2,
            "Shopping": 1,
            "uncategorized": 1,
        }


class TestCollectHistory:
    def test_stores_recent_visits_only(
        self, collector: BrowserCollector, session: Session
    ) -> None:
        added = collector.collect_history(session, days=7)
        assert added == 2
        events = list(session.exec(select(ActivityEvent)).all())
        assert all(event.event_type == "browser_visit" for event in events)
        assert {event.application for event in events} == {"chrome.exe"}
        github_event = next(
            event for event in events if event.domain == "github.com"
        )
        browser_row = session.exec(
            select(BrowserEvent).where(
                BrowserEvent.activity_event_id == github_event.id
            )
        ).one()
        assert browser_row.title == "nexus repo"
        assert browser_row.is_bookmark is False

    def test_extracts_query_from_google_visit(
        self, collector: BrowserCollector, session: Session
    ) -> None:
        collector.collect_history(session, days=7)
        row = session.exec(
            select(BrowserEvent).where(BrowserEvent.search_query.is_not(None))
        ).one()
        assert row.search_query == "python docker tutorial"

    def test_second_run_deduplicates(
        self, collector: BrowserCollector, session: Session
    ) -> None:
        assert collector.collect_history(session, days=7) == 2
        assert collector.collect_history(session, days=7) == 0


class TestCollectBookmarks:
    def test_stores_nested_bookmarks_with_domains(
        self, collector: BrowserCollector, session: Session
    ) -> None:
        added = collector.collect_bookmarks(session)
        assert added == 3
        rows = list(session.exec(select(BrowserEvent)).all())
        assert all(row.is_bookmark for row in rows)
        titles = {row.title for row in rows}
        assert {"PyPI", "MDN", "nexus repo"} <= titles
        domains = {row.domain for row in rows}
        assert {"pypi.org", "developer.mozilla.org", "github.com"} <= domains

    def test_skips_urls_already_recorded_from_history(
        self, collector: BrowserCollector, session: Session
    ) -> None:
        collector.collect_history(session, days=7)
        added = collector.collect_bookmarks(session)
        assert added == 2
        github_rows = list(
            session.exec(
                select(BrowserEvent).where(BrowserEvent.domain == "github.com")
            ).all()
        )
        assert len(github_rows) == 1
        assert github_rows[0].is_bookmark is False

    def test_repeat_collection_does_not_duplicate(
        self, collector: BrowserCollector, session: Session
    ) -> None:
        first = len(list(session.exec(select(BrowserEvent)).all()))
        collector.collect_bookmarks(session)
        after_first = len(list(session.exec(select(BrowserEvent)).all()))
        collector.collect_bookmarks(session)
        after_second = len(list(session.exec(select(BrowserEvent)).all()))
        assert first == 0
        assert after_first == after_second == 3


class TestFirefoxProfile:
    def test_reads_history_and_bookmarks(
        self, user: User, firefox_profile: Path, session: Session
    ) -> None:
        collector = BrowserCollector(user.id, profile_dirs=[firefox_profile])
        assert collector.collect_history(session, days=7) == 1
        visits = list(session.exec(select(BrowserEvent)).all())
        assert visits[0].domain == "wikipedia.org"
        assert collector._read_profile_bookmarks(firefox_profile) == [
            {"title": "Wikipedia", "url": "https://wikipedia.org/Python"}
        ]

    def test_missing_rows_are_tolerated(
        self, user: User, firefox_profile: Path, session: Session
    ) -> None:
        collector = BrowserCollector(user.id, profile_dirs=[firefox_profile])
        # arxiv row has NULL last_visit_date and must not crash or be stored.
        assert collector.collect_history(session, days=3650) >= 0
        domains = {row.domain for row in session.exec(select(BrowserEvent)).all()}
        assert "arxiv.org" not in domains


class TestSearchQueryCollection:
    def test_returns_terms_within_window(
        self, user: User, chromium_profile: Path, session: Session
    ) -> None:
        collector = BrowserCollector(user.id, profile_dirs=[chromium_profile])
        collector.collect_history(session, days=7)
        queries = collector.collect_search_queries(session, days=7)
        assert queries == ["python docker tutorial"]

    def test_window_excludes_stale_queries(
        self, user: User, tmp_path: Path, session: Session
    ) -> None:
        profile = tmp_path / "Chrome" / "User Data" / "Default"
        profile.mkdir(parents=True)
        connection = sqlite3.connect(profile / "History")
        connection.execute(
            "CREATE TABLE urls (id INTEGER PRIMARY KEY, url TEXT, title TEXT, "
            "visit_count INTEGER, last_visit_time INTEGER)"
        )
        connection.execute(
            "INSERT INTO urls VALUES (1, ?, ?, 1, ?)",
            (
                "https://www.google.com/search?q=old+rust+question",
                "old search",
                _chrome_ts(_utcnow() - timedelta(days=30)),
            ),
        )
        connection.commit()
        connection.close()
        collector = BrowserCollector(user.id, profile_dirs=[profile])
        assert collector.collect_history(session, days=7) == 0
        assert collector.collect_search_queries(session, days=7) == []


class TestApiEndpoints:
    @pytest.fixture(name="client")
    def fixture_client(self, engine) -> TestClient:
        def _override_session():
            with Session(engine) as session:
                yield session

        app.dependency_overrides[get_session] = _override_session
        client = TestClient(app)
        yield client
        app.dependency_overrides.clear()

    @pytest.fixture(name="onboarded_client")
    def fixture_onboarded_client(self, client: TestClient) -> TestClient:
        response = client.post("/api/v1/onboarding/complete")
        assert response.status_code == 200
        return client

    def test_collect_then_query_endpoints(
        self,
        onboarded_client: TestClient,
        chromium_profile: Path,
    ) -> None:
        response = onboarded_client.post(
            "/api/v1/browser/collect",
            json={"days": 7, "profile_dirs": [str(chromium_profile)]},
        )
        assert response.status_code == 200
        # 2 recent visits stored; the github bookmark duplicates a visit URL
        # so only PyPI + MDN land as standalone bookmark rows.
        assert response.json() == {"history": 2, "bookmarks": 2}

        top = onboarded_client.get("/api/v1/browser/domains/top?days=7&limit=10")
        assert top.status_code == 200
        entries = top.json()["domains"]
        counts = {entry["domain"]: entry["visit_count"] for entry in entries}
        assert counts == {
            "developer.mozilla.org": 1,
            "github.com": 1,
            "google.com": 1,
            "pypi.org": 1,
        }
        assert all("avg_duration_ms" in entry for entry in entries)

        bookmarks = onboarded_client.get("/api/v1/browser/bookmarks")
        assert bookmarks.status_code == 200
        entries = bookmarks.json()["bookmarks"]
        assert {"title": "PyPI", "domain": "pypi.org"} in entries

        searches = onboarded_client.get("/api/v1/browser/search-queries?days=7")
        assert searches.status_code == 200
        assert {"category": "Development", "count": 1} in (
            searches.json()["categories"]
        )

    def test_limit_constrains_top_domains(
        self,
        onboarded_client: TestClient,
        chromium_profile: Path,
    ) -> None:
        onboarded_client.post(
            "/api/v1/browser/collect",
            json={"days": 7, "profile_dirs": [str(chromium_profile)]},
        )
        response = onboarded_client.get(
            "/api/v1/browser/domains/top?limit=1"
        )
        assert len(response.json()["domains"]) == 1
