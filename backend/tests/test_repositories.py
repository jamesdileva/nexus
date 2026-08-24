"""Sprint 3 tests: core repositories (activity, behavior, recommendations, feedback)."""

from datetime import datetime, timedelta, timezone

import pytest

from app.db.models import (
    ActivityEvent,
    BehaviorProfile,
    Feedback,
    Recommendation,
    User,
    WorkflowPattern,
)
from app.repositories.activity import ActivityEventCreate, ActivityRepository
from app.repositories.behavior import BehaviorRepository
from app.repositories.feedback import FeedbackCreate, FeedbackRepository
from app.repositories.recommendations import (
    RecommendationCreate,
    RecommendationRepository,
)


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


class TestActivityRepository:
    def test_create_event_persists(self, session, user):
        repo = ActivityRepository(session)
        created = repo.create_event(_make_event("u-1"))

        assert isinstance(created, ActivityEvent)
        assert created.id
        fetched = session.get(ActivityEvent, created.id)
        assert fetched is not None
        assert fetched.application == "code.exe"

    def test_bulk_create(self, session, user):
        repo = ActivityRepository(session)
        events = repo.bulk_create(
            [_make_event("u-1"), _make_event("u-1", application="chrome.exe")]
        )

        assert len(events) == 2
        assert repo.get_count("u-1") == 2

    def test_get_today_summary_aggregates_by_application(self, session, user):
        now = _utcnow()
        yesterday = now - timedelta(days=1)
        repo = ActivityRepository(session)
        repo.bulk_create(
            [
                _make_event("u-1", application="code.exe", duration_ms=2000, timestamp=now),
                _make_event("u-1", application="code.exe", duration_ms=1000, timestamp=now),
                _make_event("u-1", application="chrome.exe", duration_ms=500, timestamp=now),
                # Yesterday's events must be excluded from "today".
                _make_event("u-1", application="code.exe", duration_ms=9999, timestamp=yesterday),
            ]
        )

        summary = repo.get_today_summary("u-1")

        assert summary == {"code.exe": 3000, "chrome.exe": 500}

    def test_get_history_daily_and_hourly(self, session, user):
        now = _utcnow()
        earlier_hour = now - timedelta(hours=2)
        days_ago = now - timedelta(days=2)
        repo = ActivityRepository(session)
        repo.bulk_create(
            [
                _make_event("u-1", duration_ms=1000, timestamp=now),
                _make_event("u-1", duration_ms=2500, timestamp=earlier_hour),
                _make_event("u-1", duration_ms=4000, timestamp=days_ago),
            ]
        )

        history = repo.get_history("u-1", days=7)

        assert set(history.keys()) == {"daily", "hourly"}
        assert sum(history["daily"].values()) == 7500
        assert len(history["daily"]) <= 7
        assert sum(history["hourly"].values()) == 7500

    def test_get_app_breakdown_orders_desc_and_filters_days(self, session, user):
        now = _utcnow()
        repo = ActivityRepository(session)
        repo.bulk_create(
            [
                _make_event("u-1", application="code.exe", duration_ms=1500, timestamp=now),
                _make_event("u-1", application="chrome.exe", duration_ms=9000, timestamp=now),
                # Outside the 1-day window.
                _make_event(
                    "u-1",
                    application="excel.exe",
                    duration_ms=60000,
                    timestamp=now - timedelta(days=5),
                ),
            ]
        )

        breakdown = repo.get_app_breakdown("u-1", days=1)

        assert breakdown == [
            {"application": "chrome.exe", "total_ms": 9000, "events": 1},
            {"application": "code.exe", "total_ms": 1500, "events": 1},
        ]

    def test_get_events_for_analysis_ordered_and_bounded(self, session, user):
        now = _utcnow()
        repo = ActivityRepository(session)
        repo.bulk_create(
            [
                _make_event("u-1", timestamp=now),
                _make_event("u-1", timestamp=now - timedelta(hours=3)),
                _make_event("u-1", timestamp=now - timedelta(days=10)),
            ]
        )

        events = repo.get_events_for_analysis(
            "u-1", start=now - timedelta(days=1), end=now + timedelta(minutes=1)
        )

        assert len(events) == 2
        assert events[0].timestamp < events[1].timestamp

    def test_empty_results_are_graceful(self, session, user):
        repo = ActivityRepository(session)

        assert repo.get_today_summary("nobody") == {}
        assert repo.get_history("nobody", days=7) == {"daily": {}, "hourly": {}}
        assert repo.get_app_breakdown("nobody", days=1) == []
        assert repo.get_events_for_analysis("nobody", start=_utcnow(), end=_utcnow()) == []
        assert repo.get_count("nobody") == 0


class TestBehaviorRepository:
    def test_save_profile_roundtrip(self, session, user):
        repo = BehaviorRepository(session)
        profile = BehaviorProfile(
            id="p-1",
            user_id="u-1",
            interests=["coding"],
            workflows=[],
            pain_points=[],
            profile_data={},
        )
        saved = repo.save_profile(profile)

        latest = repo.get_latest_profile("u-1")
        assert saved.id == "p-1"
        assert latest is not None and latest.id == "p-1"

    def test_get_latest_profile_prefers_newest_active(self, session, user):
        repo = BehaviorRepository(session)
        base = {"user_id": "u-1", "interests": [], "workflows": [], "pain_points": []}
        repo.save_profile(BehaviorProfile(id="old", generated_at=_utcnow() - timedelta(days=2), **base))
        repo.save_profile(BehaviorProfile(id="newest", generated_at=_utcnow(), **base))
        repo.save_profile(
            BehaviorProfile(id="inactive", active=False, generated_at=_utcnow() + timedelta(days=1), **base)
        )

        latest = repo.get_latest_profile("u-1")

        assert latest is not None and latest.id == "newest"

    def test_save_workflow_and_get_sorted_by_confidence(self, session, user):
        repo = BehaviorRepository(session)
        repo.save_workflow(WorkflowPattern(id="w-low", name="low", sequence=[], user_id="u-1", confidence=0.2))
        repo.save_workflow(WorkflowPattern(id="w-high", name="high", sequence=[], user_id="u-1", confidence=0.9))

        workflows = repo.get_workflows("u-1")

        assert [w.id for w in workflows] == ["w-high", "w-low"]

    def test_delete_stale_workflows(self, session, user):
        cutoff = _utcnow() - timedelta(days=30)
        repo = BehaviorRepository(session)
        repo.save_workflow(
            WorkflowPattern(id="stale", name="stale", sequence=[], user_id="u-1", last_seen=cutoff - timedelta(days=1))
        )
        repo.save_workflow(
            WorkflowPattern(id="fresh", name="fresh", sequence=[], user_id="u-1", last_seen=cutoff + timedelta(days=1))
        )

        repo.delete_stale_workflows("u-1", older_than=cutoff)

        remaining = repo.get_workflows("u-1")
        assert [w.id for w in remaining] == ["fresh"]

    def test_upsert_workflow_inserts_new_pattern(self, session, user):
        repo = BehaviorRepository(session)
        pattern = WorkflowPattern(
            id="w-1",
            name="code -> chrome",
            sequence=["code.exe", "chrome.exe"],
            user_id="u-1",
            frequency=5,
        )

        saved = repo.upsert_workflow(pattern)

        assert saved.id == "w-1"
        workflows = repo.get_workflows("u-1")
        assert [w.id for w in workflows] == ["w-1"]

    def test_upsert_workflow_updates_existing_by_name(self, session, user):
        repo = BehaviorRepository(session)
        first = WorkflowPattern(
            id="w-1",
            name="code -> chrome",
            sequence=["code.exe", "chrome.exe"],
            user_id="u-1",
            frequency=5,
            confidence=0.4,
            first_seen=_utcnow() - timedelta(days=3),
            last_seen=_utcnow() - timedelta(days=1),
        )
        repo.upsert_workflow(first)

        updated = repo.upsert_workflow(
            WorkflowPattern(
                id="w-2",
                name="code -> chrome",
                sequence=["code.exe", "chrome.exe"],
                user_id="u-1",
                frequency=9,
                confidence=0.8,
                first_seen=_utcnow(),
                last_seen=_utcnow(),
            )
        )

        workflows = repo.get_workflows("u-1")
        assert len(workflows) == 1
        row = workflows[0]
        assert row.id == "w-1"  # original row reused, no duplicate
        assert row.frequency == 9
        assert row.confidence == 0.8
        assert updated.id == "w-1"

    def test_upsert_workflow_keeps_earliest_first_and_latest_last_seen(self, session, user):
        repo = BehaviorRepository(session)
        earliest = _utcnow() - timedelta(days=5)
        latest = _utcnow()
        repo.upsert_workflow(
            WorkflowPattern(
                id="w-1",
                name="a -> b",
                sequence=["a.exe", "b.exe"],
                user_id="u-1",
                first_seen=earliest,
                last_seen=latest - timedelta(days=1),
            )
        )

        row = repo.upsert_workflow(
            WorkflowPattern(
                id="w-2",
                name="a -> b",
                sequence=["a.exe", "b.exe"],
                user_id="u-1",
                first_seen=latest - timedelta(days=2),
                last_seen=latest,
            )
        )

        assert row.first_seen == earliest
        assert row.last_seen == latest

    def test_purge_workflows_not_in_removes_only_undetected_for_user(self, session, user):
        other = User(id="u-2", name="Other")
        session.add(other)
        session.commit()
        repo = BehaviorRepository(session)
        repo.save_workflow(WorkflowPattern(id="keep", name="kept", sequence=[], user_id="u-1"))
        repo.save_workflow(WorkflowPattern(id="drop", name="gone", sequence=[], user_id="u-1"))
        repo.save_workflow(WorkflowPattern(id="other-users", name="gone", sequence=[], user_id="u-2"))

        repo.purge_workflows_not_in("u-1", {"kept"})

        assert [w.id for w in repo.get_workflows("u-1")] == ["keep"]
        assert [w.id for w in repo.get_workflows("u-2")] == ["other-users"]

    def test_purge_workflows_not_in_empty_set_clears_user(self, session, user):
        repo = BehaviorRepository(session)
        repo.save_workflow(WorkflowPattern(id="only", name="any", sequence=[], user_id="u-1"))

        repo.purge_workflows_not_in("u-1", set())

        assert repo.get_workflows("u-1") == []


class TestRecommendationRepository:
    def _create_rec(self, repo, user_id: str, title: str) -> Recommendation:
        return repo.create(
            RecommendationCreate(
                user_id=user_id,
                title=title,
                description="d",
                category="app_idea",
                evidence=[],
                confidence=0.5,
                potential_benefit="2 hours/month",
            )
        )

    def test_create_and_get(self, session, user):
        repo = RecommendationRepository(session)
        rec = self._create_rec(repo, "u-1", "Snippet manager")

        fetched = repo.get(rec.id)
        assert isinstance(fetched, Recommendation)
        assert fetched.status == "new"
        assert repo.get("missing") is None

    def test_get_multi_filters_status_and_limits(self, session, user):
        repo = RecommendationRepository(session)
        a = self._create_rec(repo, "u-1", "A")
        b = self._create_rec(repo, "u-1", "B")
        repo.update_status(a.id, "accepted")

        new_only = repo.get_multi("u-1", status="new")
        limited = repo.get_multi("u-1", limit=1)

        assert [r.id for r in new_only] == [b.id]
        assert len(limited) == 1

    def test_update_status_sets_fields_and_timestamp(self, session, user):
        repo = RecommendationRepository(session)
        rec = self._create_rec(repo, "u-1", "C")
        before = rec.updated_at

        updated = repo.update_status(rec.id, "dismissed", dismissed_reason="not relevant")

        assert updated is not None
        assert updated.status == "dismissed"
        assert updated.dismissed_reason == "not relevant"
        assert updated.updated_at >= before

    def test_get_new_count(self, session, user):
        repo = RecommendationRepository(session)
        a = self._create_rec(repo, "u-1", "A")
        self._create_rec(repo, "u-1", "B")
        repo.update_status(a.id, "dismissed")

        assert repo.get_new_count("u-1") == 1


class TestFeedbackRepository:
    def test_feedback_flow(self, session, user):
        rec_repo = RecommendationRepository(session)
        rec = rec_repo.create(
            RecommendationCreate(
                user_id="u-1",
                title="R",
                description="d",
                category="automation",
                evidence=[],
                confidence=0.4,
                potential_benefit="1 hour/month",
            )
        )
        repo = FeedbackRepository(session)
        repo.create(FeedbackCreate(recommendation_id=rec.id, user_id="u-1", rating="useful"))
        repo.create(FeedbackCreate(recommendation_id=rec.id, user_id="u-1", rating="useful"))
        repo.create(FeedbackCreate(recommendation_id=rec.id, user_id="u-1", rating="not_useful"))

        entries = repo.get_for_recommendation(rec.id)
        summary = repo.get_rating_summary(rec.id)

        assert len(entries) == 3
        assert summary == {"useful": 2, "not_useful": 1, "ignore": 0, "total": 3}

    def test_empty_results_are_graceful(self, session, user):
        repo = FeedbackRepository(session)

        assert repo.get_for_recommendation("missing") == []
        assert repo.get_rating_summary("missing") == {
            "useful": 0,
            "not_useful": 0,
            "ignore": 0,
            "total": 0,
        }
