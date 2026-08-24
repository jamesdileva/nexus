"""Sprint 18 tests: browser-enhanced interest detection with confidence."""

from datetime import datetime, timedelta, timezone
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient
from sqlmodel import Session

from app.api.v1.onboarding import find_default_user
from app.db.connection import get_session
from app.db.models import ActivityEvent, BrowserEvent, User
from app.main import app
from app.repositories.activity import (
    ActivityEventCreate,
    ActivityRepository,
)
from app.services.analysis import BehaviorEngineService, categorize_domain

ANCHOR = datetime(2026, 8, 21)  # fixed naive-UTC moment for deterministic tests


def _utcnow() -> datetime:
    return datetime.now(timezone.utc).replace(tzinfo=None)


def _evt(
    application: str = "code.exe", timestamp: datetime | None = None, **overrides
) -> ActivityEvent:
    payload = {
        "id": str(uuid4()),
        "user_id": "u-1",
        "event_type": "app_focus",
        "application": application,
        "duration_ms": 60000,
        "timestamp": timestamp or ANCHOR,
    }
    payload.update(overrides)
    return ActivityEvent(**payload)


def _visit(
    domain: str, duration_ms: int = 30000, timestamp: datetime | None = None
) -> dict:
    """Repository-shaped browser visit row."""
    return {
        "domain": domain,
        "visit_duration_ms": duration_ms,
        "timestamp": timestamp or ANCHOR,
    }


@pytest.fixture(name="user")
def fixture_user(session) -> User:
    user = User(
        id="u-1",
        name="Tester",
        onboarding_complete=True,
        observation_start=ANCHOR - timedelta(days=7),
    )
    session.add(user)
    session.commit()
    return user


def _store_visit(
    session: Session,
    user_id: str,
    domain: str,
    visit_duration_ms: int | None = 45000,
    timestamp: datetime | None = None,
) -> None:
    """Persist one activity event plus its linked browser metadata row."""
    moment = timestamp or ANCHOR
    event = ActivityRepository(session).create_event(
        ActivityEventCreate(
            user_id=user_id,
            event_type="browser_visit",
            application="chrome.exe",
            url=f"https://{domain}/",
            domain=domain,
            timestamp=moment,
        )
    )
    session.add(
        BrowserEvent(
            id=str(uuid4()),
            activity_event_id=event.id,
            url=f"https://{domain}/",
            domain=domain,
            visit_duration_ms=visit_duration_ms,
            timestamp=moment,
        )
    )
    session.commit()


class TestDomainCategorization:
    def test_known_domains_map_to_interest_categories(self):
        assert categorize_domain("github.com") == "Development"
        assert categorize_domain("chase.com") == "Finance"
        assert categorize_domain("imdb.com") == "Entertainment"

    def test_domain_matching_is_case_insensitive(self):
        assert categorize_domain("GitHub.COM") == "Development"

    def test_unknown_domain_is_other(self):
        assert categorize_domain("mystery-site.example") == "Other"
        assert categorize_domain(None) == "Other"


class TestBrowserVisitQueries:
    def test_returns_linked_visits_within_window(self, user, session):
        _store_visit(session, "u-1", "github.com", 90000, timestamp=ANCHOR)
        _store_visit(
            session, "u-1", "imdb.com", 45000, timestamp=ANCHOR - timedelta(days=8)
        )  # outside the observation window
        session.add(User(id="u-2", name="Other"))
        session.commit()
        _store_visit(session, "u-2", "chase.com", 45000, timestamp=ANCHOR)

        visits = ActivityRepository(session).get_browser_visits_for_analysis(
            "u-1", start=ANCHOR - timedelta(days=7), end=ANCHOR + timedelta(hours=1)
        )

        assert [(v["domain"], v["visit_duration_ms"]) for v in visits] == [
            ("github.com", 90000)
        ]

    def test_missing_duration_defaults_to_zero(self, user, session):
        _store_visit(session, "u-1", "reuters.com", visit_duration_ms=None)

        visits = ActivityRepository(session).get_browser_visits_for_analysis(
            "u-1", start=ANCHOR - timedelta(days=1), end=ANCHOR
        )

        assert visits[0]["visit_duration_ms"] == 0


class TestCombinedInterests:
    def test_browser_interests_weighted_by_visit_duration(self, session):
        visits = [
            _visit("youtube.com", duration_ms=10000),
            _visit("youtube.com", duration_ms=10000),
            _visit("youtube.com", duration_ms=10000),
            _visit("youtube.com", duration_ms=10000),
            _visit("github.com", duration_ms=200000),
        ]

        ranked = BehaviorEngineService(session)._detect_interests([], visits)

        assert ranked == ["Development", "Media"]

    def test_app_and_browser_interests_combine_into_one_list(self, session):
        events = [_evt("code.exe", duration_ms=600000)]
        visits = [_visit("chase.com", duration_ms=120000)]

        ranked = BehaviorEngineService(session)._detect_interests(events, visits)

        assert ranked == ["Development", "Finance"]

    def test_uncategorized_browser_domains_are_ignored(self, session):
        ranked = BehaviorEngineService(session)._detect_interests(
            [], [_visit("mystery-site.example")]
        )

        assert ranked == []

    def test_events_only_call_keeps_app_based_behavior(self, session):
        ranked = BehaviorEngineService(session)._detect_interests([_evt("code.exe")])

        assert ranked == ["Development"]


class TestInterestConfidence:
    def test_confidence_follows_share_times_consistency_formula(self, user, session):
        ActivityRepository(session).bulk_create(
            [
                ActivityEventCreate(
                    user_id="u-1",
                    event_type="app_focus",
                    application="code.exe",
                    duration_ms=600000,
                    timestamp=ANCHOR,
                )
            ]
        )
        _store_visit(session, "u-1", "chase.com", 200000, timestamp=ANCHOR)
        _store_visit(
            session,
            "u-1",
            "fidelity.com",
            200000,
            timestamp=ANCHOR + timedelta(days=1),
        )

        profile = BehaviorEngineService(session).build_profile(
            "u-1", now=ANCHOR + timedelta(days=1)
        )

        confidence = profile.profile_data["interest_confidence"]
        # Development: share 0.6 x consistency 1/2 = 0.3
        # Finance:     share 0.4 x consistency 2/2 = 0.4
        assert confidence == {"Development": 0.3, "Finance": 0.4}
        assert all(0.0 <= value <= 1.0 for value in confidence.values())

    def test_confidence_absent_without_evidence(self, session):
        profile = BehaviorEngineService(session).build_profile(
            "u-empty", now=ANCHOR
        )

        assert profile.interests == []
        assert profile.profile_data["interest_confidence"] == {}


@pytest.fixture(name="client")
def fixture_client(engine):
    """TestClient wired to the in-memory engine via dependency override."""

    def _override_session():
        with Session(engine) as override_session:
            yield override_session

    app.dependency_overrides[get_session] = _override_session
    client = TestClient(app)
    yield client
    app.dependency_overrides.clear()


@pytest.fixture(name="onboarded_client")
def fixture_onboarded_client(client):
    """Client whose default user has completed onboarding."""
    response = client.post("/api/v1/onboarding/complete")
    assert response.status_code == 200
    return client


class TestProfileEndpointConfidence:
    def test_profile_api_exposes_browser_interest_confidence(
        self, onboarded_client, engine
    ):
        onboarded_client.post("/api/v1/activity/events/", json={"events": []})
        with Session(engine) as request_session:
            user = find_default_user(request_session)
            user.observation_start = _utcnow() - timedelta(days=1)
            request_session.add(user)
            request_session.commit()

            ActivityRepository(request_session).create_event(
                ActivityEventCreate(
                    user_id=user.id,
                    event_type="app_focus",
                    application="code.exe",
                    duration_ms=600000,
                    timestamp=_utcnow() - timedelta(minutes=10),
                )
            )
            visit_event = ActivityRepository(request_session).create_event(
                ActivityEventCreate(
                    user_id=user.id,
                    event_type="browser_visit",
                    application="chrome.exe",
                    url="https://github.com/nexus/repo",
                    domain="github.com",
                    timestamp=_utcnow() - timedelta(minutes=5),
                )
            )
            request_session.add(
                BrowserEvent(
                    id=str(uuid4()),
                    activity_event_id=visit_event.id,
                    url="https://github.com/nexus/repo",
                    domain="github.com",
                    visit_duration_ms=123000,
                    timestamp=_utcnow(),
                )
            )
            request_session.commit()

            BehaviorEngineService(request_session).build_profile(user.id)

        response = onboarded_client.get("/api/v1/profile")

        assert response.status_code == 200
        body = response.json()
        assert "Development" in body["interests"]
        assert body["interest_confidence"]["Development"] > 0
