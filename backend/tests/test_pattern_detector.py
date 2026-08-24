"""Sprint 13 tests: PatternDetector sequential pattern mining + integration."""

from datetime import datetime, timedelta
from uuid import uuid4

from sqlmodel import Session

from app.db.models import ActivityEvent, User
from app.repositories.activity import ActivityEventCreate, ActivityRepository
from app.repositories.behavior import BehaviorRepository
from app.services.analysis import BehaviorEngineService, PatternDetector
from app.services.analysis.pattern_detector import MIN_SUPPORT

ANCHOR = datetime(2026, 8, 21)  # fixed naive-UTC moment for deterministic tests
FREQUENT = ["alpha.exe", "bravo.exe", "charlie.exe"]
RARE = ["delta.exe", "echo.exe", "foxtrot.exe"]


def _evt(application: str, timestamp: datetime, **overrides) -> ActivityEvent:
    payload = {
        "id": str(uuid4()),
        "user_id": "u-1",
        "event_type": "app_focus",
        "application": application,
        "duration_ms": 60000,
        "timestamp": timestamp,
    }
    payload.update(overrides)
    return ActivityEvent(**payload)


def _manual_scenario_events() -> list:
    """Eight daily sessions of the frequent sequence; rare one twice inside two."""
    events = []
    for day in range(8):
        base = ANCHOR - timedelta(days=day)
        for offset, app in enumerate(FREQUENT):
            events.append(_evt(app, base + timedelta(minutes=offset * 5)))
        if day < 2:
            for repeat in range(2):
                for offset, app in enumerate(RARE):
                    events.append(
                        _evt(app, base + timedelta(minutes=16 + repeat * 15 + offset))
                    )
    return events


class TestFindSequentialPatterns:
    def test_counts_contiguous_ngrams_of_two_or_more_apps(self):
        sequences = [["a", "b", "c"], ["a", "b"]]
        counts = PatternDetector().find_sequential_patterns(sequences, min_support=2)
        assert counts == {("a", "b"): 2}

    def test_below_min_support_is_excluded(self):
        sequences = [["a", "b", "c"]] * (MIN_SUPPORT - 1)
        assert PatternDetector().find_sequential_patterns(sequences, MIN_SUPPORT) == {}

    def test_at_min_support_is_included(self):
        sequences = [["a", "b", "c"]] * MIN_SUPPORT
        counts = PatternDetector().find_sequential_patterns(sequences, MIN_SUPPORT)
        assert counts[("a", "b", "c")] == MIN_SUPPORT

    def test_single_app_grams_never_counted(self):
        sequences = [["solo", "solo", "solo"]] * 10
        assert PatternDetector().find_sequential_patterns(sequences, MIN_SUPPORT) == {}


class TestCalculateConsistency:
    def test_occurrences_divided_by_unique_sessions(self):
        detector = PatternDetector()
        patterns = {("a", "b"): 8}
        assert detector.calculate_consistency(patterns, 8) == {("a", "b"): 1.0}
        assert detector.calculate_consistency(patterns, 10) == {("a", "b"): 0.8}

    def test_zero_sessions_yields_zeros(self):
        assert PatternDetector().calculate_consistency({("a", "b"): 3}, 0) == {
            ("a", "b"): 0.0
        }

    def test_counts_above_session_count_clamp_to_one(self):
        # An n-gram can repeat inside a single session, pushing raw
        # occurrences past the session count; consistency must stay <= 1.0.
        assert PatternDetector().calculate_consistency({("a", "b"): 12}, 8) == {
            ("a", "b"): 1.0
        }


class TestCalculateConfidence:
    def test_multiplies_frequency_consistency_recency(self):
        score = PatternDetector().calculate_confidence(0.8, 1.0, 0.5)
        assert score == 0.4

    def test_is_clamped_to_one(self):
        assert PatternDetector().calculate_confidence(5.0, 1.0, 1.0) == 1.0

    def test_never_negative(self):
        assert PatternDetector().calculate_confidence(-1.0, 0.5, 0.5) == 0.0


class TestDetectWorkflows:
    def test_empty_event_list_returns_empty_list(self):
        assert PatternDetector().detect_workflows([]) == []

    def test_events_without_app_focus_return_empty_list(self):
        events = [_evt("chrome.exe", ANCHOR, event_type="browser_visit")]
        assert PatternDetector().detect_workflows(events) == []

    def test_most_frequent_sequence_wins_and_rare_is_filtered(self):
        workflows = PatternDetector().detect_workflows(_manual_scenario_events())
        assert workflows, "expected at least one detected workflow"
        top = workflows[0]
        assert top.sequence == FREQUENT
        assert top.frequency == 8
        assert not any(set(RARE) & set(app for w in workflows for app in w.sequence))

    def test_consistency_is_eight_over_eight_sessions(self):
        top = PatternDetector().detect_workflows(_manual_scenario_events())[0]
        assert top.consistency == 1.0

    def test_intra_session_repeats_clamp_consistency_to_one(self):
        # "a b a b" per session: ("a","b") occurs twice per session, so raw
        # occurrences (12) exceed the session count (6).
        events = []
        for day in range(MIN_SUPPORT + 1):
            base = ANCHOR - timedelta(days=day)
            for minute, app in enumerate(("alpha.exe", "bravo.exe") * 2):
                events.append(_evt(app, base + timedelta(minutes=minute * 5)))
        workflows = PatternDetector().detect_workflows(events)
        ab = next(w for w in workflows if w.sequence == ["alpha.exe", "bravo.exe"])
        assert ab.frequency == 2 * (MIN_SUPPORT + 1)
        assert ab.consistency == 1.0

    def test_confidence_stays_between_zero_and_one(self):
        workflows = PatternDetector().detect_workflows(_manual_scenario_events())
        assert workflows
        assert all(0.0 <= w.confidence <= 1.0 for w in workflows)

    def test_patterns_require_two_distinct_apps(self):
        events = [
            _evt("code.exe", ANCHOR.replace(hour=9, minute=minute))
            for minute in range(60)
        ]
        assert PatternDetector().detect_workflows(events) == []

    def test_consecutive_duplicate_apps_collapse_to_one_step(self):
        events = []
        for day in range(MIN_SUPPORT + 1):
            base = ANCHOR - timedelta(days=day)
            events.append(_evt("code.exe", base))
            events.append(_evt("code.exe", base + timedelta(minutes=1)))
        assert PatternDetector().detect_workflows(events) == []

    def test_recency_lowers_confidence_for_stale_patterns(self):
        events = []
        for day in range(MIN_SUPPORT + 3):
            fresh_base = ANCHOR - timedelta(days=day)
            stale_base = ANCHOR - timedelta(days=day + 60)
            for offset in range(3):
                events.append(_evt(FREQUENT[offset], fresh_base + timedelta(minutes=offset * 5)))
                events.append(_evt(RARE[offset], stale_base + timedelta(minutes=offset * 5)))
        workflows = PatternDetector().detect_workflows(events)
        by_name = {tuple(w.sequence): w for w in workflows}
        fresh, stale = by_name[tuple(FREQUENT)], by_name[tuple(RARE)]
        assert fresh.frequency == stale.frequency
        assert fresh.confidence > stale.confidence
        assert 0.0 <= stale.confidence <= 1.0

    def test_pattern_fields_are_populated(self):
        top = PatternDetector().detect_workflows(
            _manual_scenario_events(), user_id="u-1"
        )[0]
        assert top.user_id == "u-1"
        assert top.name == " -> ".join(FREQUENT)
        assert top.first_seen <= top.last_seen


class TestGetAppSequence:
    def test_returns_only_app_focus_events_in_window_ordered(self, session):
        repo = ActivityRepository(session)

        def create(app: str, minute: int, **overrides):
            return repo.create_event(
                ActivityEventCreate(
                    user_id="u-1",
                    event_type=overrides.pop("event_type", "app_focus"),
                    application=app,
                    timestamp=ANCHOR + timedelta(minutes=minute),
                    **overrides,
                )
            )

        create("alpha.exe", 10)
        create("chrome.exe", 12, event_type="browser_visit")
        create("bravo.exe", 20)
        create("later.exe", 200)  # outside window end
        create("earlier.exe", -10)  # outside window start
        repo.create_event(
            ActivityEventCreate(
                user_id="u-2",
                event_type="app_focus",
                application="other_user.exe",
                timestamp=ANCHOR + timedelta(minutes=30),
            )
        )

        sequence = repo.get_app_sequence(
            "u-1", ANCHOR, ANCHOR + timedelta(minutes=120)
        )
        assert [event.application for event in sequence] == ["alpha.exe", "bravo.exe"]


def _persistable_events(user_id: str) -> list[ActivityEventCreate]:
    payloads = []
    for day in range(8):
        base = ANCHOR - timedelta(days=day)
        for offset, app in enumerate(FREQUENT):
            payloads.append(
                {
                    "user_id": user_id,
                    "event_type": "app_focus",
                    "application": app,
                    "duration_ms": 60000,
                    "timestamp": base + timedelta(minutes=offset * 5),
                }
            )
    return [ActivityEventCreate(**payload) for payload in payloads]


class TestEngineIntegration:
    def test_build_profile_persists_detected_workflows(self, session):
        user = User(id="u-1", name="Tester", observation_start=ANCHOR - timedelta(days=30))
        session.add(user)
        ActivityRepository(session).bulk_create(_persistable_events("u-1"))

        profile = BehaviorEngineService(session).build_profile("u-1")

        saved = BehaviorRepository(session).get_workflows("u-1")
        assert len(saved) == 3  # ABC plus its two frequent sub-patterns
        full = next(w for w in saved if w.sequence == FREQUENT)
        assert (full.frequency, full.consistency) == (8, 1.0)
        assert sorted(profile.workflows) == sorted(w.id for w in saved)
