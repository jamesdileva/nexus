"""Sprint 9 tests: BehaviorEngineService, PatternDetector, FrictionDetector."""

import re
from datetime import datetime, timedelta, timezone
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient
from sqlmodel import Session, select

from app.api.v1.onboarding import find_default_user
from app.db.connection import get_session
from app.db.models import ActivityEvent, BehaviorProfile, User, WorkflowPattern
from app.main import app
from app.repositories.activity import ActivityEventCreate, ActivityRepository
from app.repositories.behavior import BehaviorRepository
from app.services.analysis import (
    BehaviorEngineService,
    FrictionDetector,
    PatternDetector,
    categorize_event,
    load_categories,
)

ANCHOR = datetime(2026, 8, 21)  # fixed naive-UTC moment for deterministic tests


def _utcnow() -> datetime:
    return datetime.now(timezone.utc).replace(tzinfo=None)


def _evt(application: str = "code.exe", timestamp: datetime | None = None, **overrides) -> ActivityEvent:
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


def _alternating(app_a: str, app_b: str, count: int, start: datetime, step_minutes: int):
    return [
        _evt(
            application=app_a if index % 2 == 0 else app_b,
            timestamp=start + timedelta(minutes=index * step_minutes),
        )
        for index in range(count)
    ]


class TestCategories:
    def test_categories_file_loads_with_expected_sections(self):
        categories = load_categories()
        assert set(categories) == {"applications", "domains"}
        assert categories["applications"]["code.exe"] == "Development"

    def test_known_app_maps_to_category(self):
        event = _evt(application="Code.exe")
        assert categorize_event(event) == "Development"

    def test_banking_domain_maps_to_finance(self):
        event = _evt(application="chrome.exe", domain="chase.com")
        assert categorize_event(event) == "Finance"

    def test_domain_takes_precedence_over_application(self):
        event = _evt(application="chrome.exe", domain="GitHub.COM")
        assert categorize_event(event) == "Development"

    def test_unknown_app_defaults_to_other(self):
        event = _evt(application="mystery_tool.exe")
        assert categorize_event(event) == "Other"


class TestDetectInterests:
    def test_categories_ranked_by_engagement_time(self, session):
        events = [
            _evt("code.exe", duration_ms=600000),
            _evt("slack.exe", duration_ms=200000),
            _evt("chrome.exe", domain="chase.com", duration_ms=100000),
        ]
        engine = BehaviorEngineService(session)
        assert engine._detect_interests(events) == [
            "Development",
            "Communication",
            "Finance",
        ]

    def test_uncategorized_events_yield_no_interests(self, session):
        engine = BehaviorEngineService(session)
        assert engine._detect_interests([_evt("mystery_tool.exe")]) == []


class TestExcessiveSwitching:
    def test_flags_hour_above_threshold(self):
        events = _alternating("code.exe", "chrome.exe", 14, ANCHOR.replace(hour=9), 4)
        signals = [s for s in FrictionDetector().detect(events) if s["type"] == "excessive_switching"]
        assert len(signals) == 1
        signal = signals[0]
        assert signal["count"] == 13
        assert signal["threshold"] == 10
        assert signal["severity"] == "medium"
        assert signal["context"]

    def test_exactly_at_threshold_does_not_fire(self):
        events = _alternating("code.exe", "chrome.exe", 11, ANCHOR.replace(hour=9), 4)
        signals = FrictionDetector().detect(events)
        assert not any(s["type"] == "excessive_switching" for s in signals)

    def test_calm_usage_does_not_fire(self):
        events = [_evt(timestamp=ANCHOR.replace(hour=9, minute=i)) for i in range(4)]
        assert FrictionDetector().detect(events) == []


class TestSwitchingSeverityBands:
    def test_high_above_twenty_switches(self):
        assert FrictionDetector().switching_severity(21) == "high"
        assert FrictionDetector().switching_severity(30) == "high"

    def test_medium_between_ten_and_twenty(self):
        assert FrictionDetector().switching_severity(11) == "medium"
        assert FrictionDetector().switching_severity(20) == "medium"

    def test_low_between_five_and_ten(self):
        assert FrictionDetector().switching_severity(5) == "low"
        assert FrictionDetector().switching_severity(10) == "low"

    def test_detected_hour_uses_band_severity(self):
        events = _alternating("code.exe", "chrome.exe", 24, ANCHOR.replace(hour=9), 2)
        signals = [
            s
            for s in FrictionDetector().detect(events)
            if s["type"] == "excessive_switching"
        ]
        assert signals[0]["count"] == 23
        assert signals[0]["severity"] == "high"

    def test_detect_never_emits_low_severity(self):
        detector = FrictionDetector()
        mornings = [
            _evt("outlook.exe", timestamp=ANCHOR.replace(hour=8) - timedelta(days=offset))
            for offset in range(3)
        ]
        stale_visit = _evt(
            "chrome.exe",
            timestamp=ANCHOR - timedelta(hours=72),
            event_type="browser_visit",
            url="https://old.example.com/article",
        )
        repeated = _alternating("chrome.exe", "slack.exe", 12, ANCHOR.replace(hour=10), 5)
        switching = _alternating("code.exe", "chrome.exe", 14, ANCHOR.replace(hour=9), 4)
        signals = (
            detector.detect(mornings)
            + detector.detect(repeated)
            + detector.detect(switching)
            + detector.detect([stale_visit], now=ANCHOR)
        )
        assert len(signals) >= 4
        assert {s["severity"] for s in signals}.isdisjoint({"low"})


class TestHeatmapContextContract:
    # Mirrors SWITCHING_CONTEXT_RE in frontend FrictionHeatmap.tsx, which
    # silently skips any excessive_switching context it cannot parse.
    FRONTEND_SWITCHING_CONTEXT_RE = re.compile(r"(\d{4}-\d{2}-\d{2}) (\d{2}):00")

    def test_switching_context_matches_frontend_heatmap_regex(self):
        events = _alternating("code.exe", "chrome.exe", 24, ANCHOR.replace(hour=9), 2)
        signals = [
            s
            for s in FrictionDetector().detect(events)
            if s["type"] == "excessive_switching"
        ]
        assert signals
        for signal in signals:
            match = self.FRONTEND_SWITCHING_CONTEXT_RE.search(signal["context"])
            assert match is not None, f"heatmap cannot parse: {signal['context']!r}"
            day, hour = match.groups()
            assert int(hour) < 24
            assert f"{day} {hour}:00" in signal["context"]


class TestRecommendationHints:
    def test_every_signal_has_non_empty_recommendation_hint(self):
        events = _alternating("code.exe", "chrome.exe", 14, ANCHOR.replace(hour=9), 4)
        signals = FrictionDetector().detect(events)
        assert signals
        for signal in signals:
            assert signal["recommendation_hint"]

    def test_switching_hint_links_context_switch_minimizer_template(self):
        events = _alternating("code.exe", "chrome.exe", 14, ANCHOR.replace(hour=9), 4)
        signals = [s for s in FrictionDetector().detect(events) if s["type"] == "excessive_switching"]
        assert "Context Switch Minimizer" in signals[0]["recommendation_hint"]

    def test_repeated_actions_hint_links_startup_automator_template(self):
        events = _alternating("chrome.exe", "slack.exe", 12, ANCHOR.replace(hour=10), 5)
        signals = [s for s in FrictionDetector().detect(events) if s["type"] == "repeated_actions"]
        assert "Daily Startup Automator" in signals[0]["recommendation_hint"]

    def test_manual_process_hint_links_workflow_automation_template(self):
        events = []
        for day_offset in range(3):
            morning = ANCHOR.replace(hour=8) - timedelta(days=day_offset)
            events.append(_evt("outlook.exe", timestamp=morning))
        signals = [s for s in FrictionDetector().detect(events) if s["type"] == "manual_process"]
        assert "Workflow Automation" in signals[0]["recommendation_hint"]

    def test_abandoned_tabs_hint_links_tab_manager_template(self):
        stale_visit = _evt(
            "chrome.exe",
            timestamp=ANCHOR - timedelta(hours=72),
            event_type="browser_visit",
            url="https://old.example.com/article",
        )
        signals = [s for s in FrictionDetector().detect([stale_visit], now=ANCHOR) if s["type"] == "abandoned_tabs"]
        assert "Tab Manager" in signals[0]["recommendation_hint"]

    def test_profile_pain_points_carry_hints(self, session):
        events = _alternating("code.exe", "chrome.exe", 14, ANCHOR.replace(hour=9), 4)
        pain_points = BehaviorEngineService(session)._detect_friction(events)
        assert pain_points
        assert all("recommendation_hint" in point for point in pain_points)


class TestDetectorFrictionScore:
    def test_empty_signals_score_zero(self):
        assert FrictionDetector().calculate_friction_score([]) == 0.0

    def test_weighted_sum_matches_engine_aggregation(self):
        pain_points = [{"severity": "medium"}, {"severity": "medium"}, {"severity": "high"}]
        assert (
            FrictionDetector().calculate_friction_score(pain_points)
            == BehaviorEngineService._calculate_friction_score(pain_points)
            == 0.65
        )


class TestPublicDetectorMethods:
    def test_each_signal_type_detectable_independently(self):
        detector = FrictionDetector()
        ordered = sorted(
            _alternating("code.exe", "chrome.exe", 14, ANCHOR.replace(hour=9), 4),
            key=lambda event: event.timestamp,
        )
        assert len(detector.detect_excessive_switching(ordered)) == 1
        assert detector.detect_repeated_actions([]) == []
        assert detector.detect_manual_processes([]) == []
        assert detector.detect_abandoned_tabs([], now=ANCHOR) == []


class TestRepeatedActions:
    def test_flags_pair_repeated_six_times(self):
        events = _alternating("chrome.exe", "slack.exe", 12, ANCHOR.replace(hour=10), 5)
        signals = [s for s in FrictionDetector().detect(events) if s["type"] == "repeated_actions"]
        assert len(signals) == 1
        assert signals[0]["count"] == 6
        assert signals[0]["threshold"] == 5

    def test_five_occurrences_does_not_fire(self):
        events = _alternating("chrome.exe", "slack.exe", 10, ANCHOR.replace(hour=10), 5)
        signals = FrictionDetector().detect(events)
        assert not any(s["type"] == "repeated_actions" for s in signals)


class TestManualProcess:
    def test_flags_app_opened_three_mornings(self):
        events = []
        for day_offset in range(3):
            morning = ANCHOR.replace(hour=8) - timedelta(days=day_offset)
            events.append(_evt("outlook.exe", timestamp=morning))
            events.append(_evt("code.exe", timestamp=morning + timedelta(minutes=30)))
        signals = [s for s in FrictionDetector().detect(events) if s["type"] == "manual_process"]
        assert len(signals) == 1
        assert signals[0]["count"] == 3
        assert signals[0]["threshold"] == 3
        assert "code.exe" in signals[0]["context"]

    def test_two_mornings_do_not_fire(self):
        events = []
        for day_offset in range(2):
            morning = ANCHOR.replace(hour=8) - timedelta(days=day_offset)
            events.append(_evt("outlook.exe", timestamp=morning))
        assert FrictionDetector().detect(events) == []


class TestAbandonedTabs:
    def test_flags_stale_single_visit_url(self):
        stale_visit = _evt(
            "chrome.exe",
            timestamp=ANCHOR - timedelta(hours=72),
            event_type="browser_visit",
            url="https://old.example.com/article",
            domain="old.example.com",
        )
        signals = [s for s in FrictionDetector().detect([stale_visit], now=ANCHOR) if s["type"] == "abandoned_tabs"]
        assert len(signals) == 1
        assert signals[0]["count"] == 1
        assert signals[0]["threshold"] == 48

    def test_recent_and_revisited_urls_are_not_flagged(self):
        recent = _evt(
            "chrome.exe",
            timestamp=ANCHOR - timedelta(hours=1),
            event_type="browser_visit",
            url="https://fresh.example.com",
        )
        revisited = [
            _evt(
                "chrome.exe",
                timestamp=ANCHOR - timedelta(hours=72),
                event_type="browser_visit",
                url="https://revisited.example.com",
            ),
            _evt(
                "chrome.exe",
                timestamp=ANCHOR - timedelta(hours=1),
                event_type="browser_visit",
                url="https://revisited.example.com",
            ),
        ]
        signals = FrictionDetector().detect([recent, *revisited], now=ANCHOR)
        assert not any(s["type"] == "abandoned_tabs" for s in signals)


class TestFrictionScore:
    def test_empty_pain_points_score_zero(self, session):
        assert BehaviorEngineService._calculate_friction_score([]) == 0.0

    def test_weighted_sum_of_severities(self, session):
        pain_points = [{"severity": "medium"}, {"severity": "medium"}, {"severity": "high"}]
        assert BehaviorEngineService._calculate_friction_score(pain_points) == 0.65

    def test_score_is_capped_at_one(self, session):
        pain_points = [{"severity": "high"}] * 10
        assert BehaviorEngineService._calculate_friction_score(pain_points) == 1.0


@pytest.fixture(name="seeded_user")
def fixture_seeded_user(session) -> User:
    user = User(id="u-1", name="Tester", observation_start=ANCHOR - timedelta(days=7))
    session.add(user)
    session.commit()
    session.refresh(user)
    return user


def _bulk_events(user_id: str, base: datetime | None = None) -> list[ActivityEventCreate]:
    base = base or ANCHOR.replace(hour=9)
    payloads = []
    for index in range(6):  # calm development block
        payloads.append(
            {
                "user_id": user_id,
                "event_type": "app_focus",
                "application": "code.exe",
                "duration_ms": 300000,
                "timestamp": base + timedelta(minutes=index),
            }
        )
    payloads.append(
        {
            "user_id": user_id,
            "event_type": "browser_visit",
            "application": "chrome.exe",
            "domain": "paypal.com",
            "url": "https://paypal.com/",
            "duration_ms": 120000,
            "timestamp": base + timedelta(minutes=5),
        }
    )
    return [ActivityEventCreate(**payload) for payload in payloads]


class TestBuildProfile:
    def test_profile_is_built_and_persisted(self, seeded_user, session):
        ActivityRepository(session).bulk_create(_bulk_events("u-1"))
        profile = BehaviorEngineService(session).build_profile(str(seeded_user.id))

        saved = BehaviorRepository(session).get_latest_profile("u-1")
        assert saved is not None and saved.id == profile.id
        assert profile.interests[0] == "Development"
        assert "Finance" in profile.interests
        assert isinstance(profile.pain_points, list)
        assert profile.workflows == []
        assert 0.0 <= profile.friction_score <= 1.0
        assert profile.profile_data["event_count"] == len(_bulk_events("u-1"))
        assert "interest_confidence" in profile.profile_data

    def test_profile_without_events_is_empty_but_saved(self, session):
        profile = BehaviorEngineService(session).build_profile("u-empty")
        saved = BehaviorRepository(session).get_latest_profile("u-empty")
        assert saved is not None and saved.id == profile.id
        assert profile.interests == []
        assert profile.pain_points == []
        assert profile.friction_score == 0.0

    def _workflow_events(self, user_id: str) -> list[ActivityEventCreate]:
        """Five sessions (each split by a >30-min gap) of code.exe -> chrome.exe."""
        base = ANCHOR.replace(hour=6)
        payloads = []
        for session_index in range(5):
            start = base + timedelta(hours=2 * session_index)
            payloads.append(
                {
                    "user_id": user_id,
                    "event_type": "app_focus",
                    "application": "code.exe",
                    "duration_ms": 60000,
                    "timestamp": start,
                }
            )
            payloads.append(
                {
                    "user_id": user_id,
                    "event_type": "app_focus",
                    "application": "chrome.exe",
                    "duration_ms": 60000,
                    "timestamp": start + timedelta(minutes=1),
                }
            )
        return [ActivityEventCreate(**payload) for payload in payloads]

    def test_rebuild_upserts_workflows_without_duplicates(self, seeded_user, session):
        ActivityRepository(session).bulk_create(self._workflow_events("u-1"))

        first = BehaviorEngineService(session).build_profile("u-1")

        workflows = BehaviorRepository(session).get_workflows("u-1")
        assert [w.name for w in workflows] == ["code.exe -> chrome.exe"]
        saved_id = workflows[0].id
        assert first.workflows == [saved_id]

    def test_rebuild_supersedes_prior_active_profiles(self, seeded_user, session):
        ActivityRepository(session).bulk_create(_bulk_events("u-1"))
        repo = BehaviorRepository(session)

        first = BehaviorEngineService(session).build_profile("u-1")
        second = BehaviorEngineService(session).build_profile("u-1")

        profiles = list(session.exec(select(BehaviorProfile)).all())
        assert len(profiles) == 2
        active = [p for p in profiles if p.active]
        assert len(active) == 1 and active[0].id == second.id
        assert first.active is False
        assert repo.get_latest_profile("u-1").id == second.id

    def test_supersede_is_scoped_to_the_profile_owner(self, seeded_user, session):
        other = User(id="u-2", name="Other", observation_start=ANCHOR - timedelta(days=7))
        session.add(other)
        session.commit()
        ActivityRepository(session).bulk_create(_bulk_events("u-1"))

        BehaviorEngineService(session).build_profile("u-1")
        other_first = BehaviorEngineService(session).build_profile("u-2")
        BehaviorEngineService(session).build_profile("u-1")

        others = [
            p
            for p in session.exec(select(BehaviorProfile)).all()
            if p.user_id == "u-2"
        ]
        assert [p.id for p in others if p.active] == [other_first.id]

    def test_rebuild_purges_stale_and_reuses_detected_row_ids(self, seeded_user, session):
        BehaviorRepository(session).save_workflow(
            WorkflowPattern(
                id="stale-wf",
                name="old.exe -> gone.exe",
                sequence=["old.exe", "gone.exe"],
                user_id="u-1",
            )
        )
        ActivityRepository(session).bulk_create(self._workflow_events("u-1"))

        BehaviorEngineService(session).build_profile("u-1")
        repo = BehaviorRepository(session)
        after_first = {w.name: w.id for w in repo.get_workflows("u-1")}
        assert "old.exe -> gone.exe" not in after_first

        # Second rebuild: same evidence, so the row must be reused, not duplicated.
        BehaviorEngineService(session).build_profile("u-1")
        workflows = repo.get_workflows("u-1")
        assert len(workflows) == 1
        assert workflows[0].id == after_first["code.exe -> chrome.exe"]


class TestPatternDetectorBasics:
    def test_detect_workflows_handles_empty_input(self):
        assert PatternDetector().detect_workflows([]) == []

    def test_detect_cycles_returns_empty_stub(self):
        assert PatternDetector().detect_cycles([_evt()]) == []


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


class TestProfileEndpoint:
    def test_get_profile_returns_generated_profile(self, onboarded_client, engine):
        response = onboarded_client.post("/api/v1/activity/events/", json={"events": []})
        assert response.status_code == 200

        with Session(engine) as request_session:
            user = find_default_user(request_session)
            assert user is not None
            user.observation_start = _utcnow() - timedelta(days=7)
            request_session.add(user)
            request_session.commit()
            ActivityRepository(request_session).bulk_create(
                _bulk_events(user.id, base=_utcnow() - timedelta(minutes=30))
            )
            BehaviorEngineService(request_session).build_profile(user.id)

        response = onboarded_client.get("/api/v1/profile")
        assert response.status_code == 200
        body = response.json()
        assert body["interests"][0] == "Development"
        assert "Finance" in body["interests"]
        assert body["generated_at"] is not None
        assert 0.0 <= body["friction_score"] <= 1.0
