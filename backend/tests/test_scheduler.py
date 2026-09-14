"""Sprint 23 tests: recommendation scheduling and post-profile trigger."""

import asyncio
from datetime import datetime, timedelta, timezone
from uuid import uuid4

import pytest
from sqlmodel import Session

from app.db.models import BehaviorProfile, Recommendation, User
from app.repositories.activity import ActivityRepository
from app.repositories.behavior import BehaviorRepository
from app.repositories.recommendations import RecommendationRepository
from app.services.analysis.behavior_engine import BehaviorEngineService
from app.services.recommendations.opportunity_engine import (
    OpportunityEngineService,
)
from app.services.scheduling.recommendation_scheduler import (
    RecommendationScheduler,
    maybe_generate_recommendations,
    observation_period_complete,
)


def _utcnow() -> datetime:
    return datetime.now(timezone.utc).replace(tzinfo=None)


SWITCH_SIGNAL = {
    "type": "excessive_switching",
    "severity": "medium",
    "count": 14,
    "threshold": 10,
    "context": "14 app switches during 2026-08-20 09:00",
}


def _profile(user_id: str, pain_points: list[dict]) -> BehaviorProfile:
    """Behavior profile with the given friction signals."""
    return BehaviorProfile(
        id=str(uuid4()),
        user_id=user_id,
        interests=[],
        workflows=[],
        pain_points=pain_points,
        friction_score=0.2,
        profile_data={},
        generated_at=_utcnow(),
        active=True,
    )


def _make_user(
    session: Session,
    *,
    id: str | None = None,
    created_at: datetime | None = None,
    onboarding_complete: bool = True,
    started_days_ago: int | None = 30,
    observation_days: int = 14,
) -> User:
    """Insert a user whose observation window started days ago (or never)."""
    user = User(
        id=id or str(uuid4()),
        name="Scheduled User",
        onboarding_complete=onboarding_complete,
        observation_start=(
            _utcnow() - timedelta(days=started_days_ago)
            if started_days_ago is not None
            else None
        ),
        observation_days=observation_days,
        created_at=created_at or _utcnow(),
    )
    session.add(user)
    session.commit()
    session.refresh(user)
    return user


def _scheduler(engine) -> RecommendationScheduler:
    """Scheduler bound to the in-memory test database."""
    return RecommendationScheduler(session_factory=lambda: Session(engine))


class TestObservationGate:
    def test_missing_user_never_passes(self) -> None:
        assert observation_period_complete(None) is False

    def test_unstarted_observation_is_incomplete(self, session: Session) -> None:
        user = _make_user(session, started_days_ago=None)
        assert observation_period_complete(user) is False

    def test_partial_observation_is_incomplete(self, session: Session) -> None:
        user = _make_user(session, started_days_ago=3, observation_days=14)
        assert observation_period_complete(user) is False

    def test_completed_observation_passes(self, session: Session) -> None:
        user = _make_user(session, started_days_ago=14, observation_days=14)
        assert observation_period_complete(user) is True

    def test_incomplete_onboarding_blocks_even_with_elapsed_window(
        self, session: Session
    ) -> None:
        user = _make_user(session, onboarding_complete=False, started_days_ago=60)
        assert observation_period_complete(user) is False


class TestRunNow:
    def test_run_now_without_any_user_returns_empty(self, engine) -> None:
        assert _scheduler(engine).run_now() == []

    def test_run_now_waits_for_the_observation_period(self, session, engine) -> None:
        user = _make_user(session, started_days_ago=2)
        BehaviorRepository(session).save_profile(_profile(user.id, [SWITCH_SIGNAL]))
        assert _scheduler(engine).run_now() == []
        assert RecommendationRepository(session).get_multi(user.id) == []

    def test_run_now_generates_after_observation_completes(
        self, session, engine
    ) -> None:
        user = _make_user(session, started_days_ago=30)
        BehaviorRepository(session).save_profile(
            _profile(user.id, [dict(SWITCH_SIGNAL)])
        )
        created = _scheduler(engine).run_now()
        assert len(created) == 1
        assert created[0].evidence
        stored = RecommendationRepository(session).get_multi(user.id)
        assert [rec.title for rec in stored] == [created[0].title]

    def test_second_run_now_does_not_duplicate(self, session, engine) -> None:
        user = _make_user(session, started_days_ago=30)
        BehaviorRepository(session).save_profile(
            _profile(user.id, [dict(SWITCH_SIGNAL)])
        )
        scheduler = _scheduler(engine)
        assert len(scheduler.run_now()) == 1
        assert scheduler.run_now() == []
        assert len(RecommendationRepository(session).get_multi(user.id)) == 1

    def test_run_now_targets_the_default_user_only(self, session, engine) -> None:
        first = _make_user(session, created_at=_utcnow() - timedelta(minutes=2))
        second = _make_user(session, created_at=_utcnow() - timedelta(minutes=1))
        BehaviorRepository(session).save_profile(
            _profile(first.id, [dict(SWITCH_SIGNAL)])
        )
        BehaviorRepository(session).save_profile(
            _profile(second.id, [dict(SWITCH_SIGNAL)])
        )
        created = _scheduler(engine).run_now()
        assert created
        assert {rec.user_id for rec in created} == {first.id}

    def test_run_now_survives_missing_default_user_profile(
        self, session, engine
    ) -> None:
        _make_user(session)
        assert _scheduler(engine).run_now() == []


class TestProfileBuildHook:
    def test_build_profile_does_not_generate_before_observation_completes(
        self, session, monkeypatch
    ) -> None:
        user = _make_user(session, started_days_ago=1)
        calls: list[str] = []
        monkeypatch.setattr(
            OpportunityEngineService,
            "generate_recommendations",
            lambda self, user_id: calls.append(user_id) or [],
        )
        BehaviorEngineService(session).build_profile(user.id)
        assert calls == []
        assert RecommendationRepository(session).get_multi(user.id) == []

    def test_build_profile_triggers_generation_once_observation_completes(
        self, session, monkeypatch
    ) -> None:
        user = _make_user(session, started_days_ago=30)
        calls: list[str] = []
        monkeypatch.setattr(
            OpportunityEngineService,
            "generate_recommendations",
            lambda self, user_id: calls.append(user_id) or [],
        )
        BehaviorEngineService(session).build_profile(user.id)
        assert calls == [user.id]

    def test_hook_failure_never_breaks_profile_build(
        self, session, monkeypatch
    ) -> None:
        user = _make_user(session, started_days_ago=30)

        def boom(self, user_id):
            raise RuntimeError("generator exploded")

        monkeypatch.setattr(OpportunityEngineService, "generate_recommendations", boom)
        profile = BehaviorEngineService(session).build_profile(user.id)
        assert profile.user_id == user.id
        assert maybe_generate_recommendations(session, user.id) == []

    def test_maybe_generate_skips_unknown_user(self, session) -> None:
        assert maybe_generate_recommendations(session, "ghost") == []


class TestScheduleDailyLoop:
    def test_default_interval_is_twenty_four_hours(self) -> None:
        assert RecommendationScheduler().interval_seconds == 86400.0

    def test_loop_runs_generation_every_interval(self, engine, monkeypatch) -> None:
        scheduler = _scheduler(engine)
        scheduler.interval_seconds = 0.01
        calls: list[int] = []
        monkeypatch.setattr(scheduler, "run_now", lambda: calls.append(1))

        async def scenario() -> int:
            task = asyncio.create_task(scheduler.schedule_daily())
            await asyncio.sleep(0.08)
            task.cancel()
            with pytest.raises(asyncio.CancelledError):
                await task
            return len(calls)

        assert asyncio.run(scenario()) >= 2

    def test_startup_catch_up_runs_without_waiting_full_interval(
        self, engine, monkeypatch
    ) -> None:
        """Reload must not reset a 24h countdown: first pass is immediate."""
        scheduler = _scheduler(engine)
        scheduler.interval_seconds = 3600.0
        calls: list[int] = []
        monkeypatch.setattr(scheduler, "run_now", lambda: calls.append(1))

        async def scenario() -> int:
            task = asyncio.create_task(
                scheduler.schedule_daily(startup_delay_seconds=0)
            )
            await asyncio.sleep(0.05)
            task.cancel()
            with pytest.raises(asyncio.CancelledError):
                await task
            return len(calls)

        assert asyncio.run(scenario()) >= 1

    def test_run_now_builds_missing_profile_then_generates(
        self, session, engine
    ) -> None:
        """End-to-end catch-up: events -> profile -> recommendations."""
        from app.repositories.activity import ActivityEventCreate

        user = _make_user(session, started_days_ago=30)
        repo_events = ActivityRepository(session)
        base = _utcnow() - timedelta(days=10, hours=2)
        for index in range(12):
            repo_events.create_event(
                ActivityEventCreate(
                    user_id=user.id,
                    event_type="app_focus",
                    application=f"app{index:02d}.exe",
                    duration_ms=60000,
                    timestamp=base + timedelta(minutes=index),
                )
            )
        assert BehaviorRepository(session).get_latest_profile(user.id) is None
        created = _scheduler(engine).run_now()
        assert BehaviorRepository(session).get_latest_profile(user.id) is not None
        stored = RecommendationRepository(session).get_multi(user.id)
        assert len(stored) == len(created)
