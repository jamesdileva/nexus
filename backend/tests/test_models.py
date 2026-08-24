"""Tests for Sprint 2: database schema creation and model roundtrips."""

from sqlalchemy import inspect

from app.db.connection import init_db

EXPECTED_TABLES = {
    "users",
    "activity_events",
    "browser_events",
    "workflow_patterns",
    "behavior_profiles",
    "recommendations",
    "feedback",
}

EXPECTED_INDEXES = {
    "idx_activity_timestamp",
    "idx_activity_user_type",
    "idx_activity_app",
    "idx_browser_domain",
    "idx_recommendations_user_status",
    "idx_feedback_rec",
    "idx_workflow_user_confidence",
}


def test_init_db_creates_all_tables(engine) -> None:
    init_db(engine)  # must be safe to call repeatedly
    names = set(inspect(engine).get_table_names())
    missing = EXPECTED_TABLES - names
    assert not missing, f"missing tables: {missing}"


def test_init_db_creates_all_indexes(engine) -> None:
    init_db(engine)
    inspector = inspect(engine)
    existing = {
        idx["name"]
        for table in EXPECTED_TABLES
        for idx in inspector.get_indexes(table)
    }
    missing = EXPECTED_INDEXES - existing
    assert not missing, f"missing indexes: {missing}"


def test_activity_event_roundtrip_with_metadata(session) -> None:
    from app.db.models import ActivityEvent, User

    session.add(User(id="u1", name="tester"))
    event = ActivityEvent(
        id="e1",
        user_id="u1",
        event_type="app_focus",
        application="code.exe",
        window_title="main.py - nexus",
        duration_ms=1500,
        sequence_id=3,
    )
    event.metadata_ = {"window_class": "Code"}
    session.add(event)
    session.commit()

    stored = session.get(ActivityEvent, "e1")
    assert stored is not None
    assert stored.application == "code.exe"
    assert stored.duration_ms == 1500
    assert stored.metadata_ == {"window_class": "Code"}
    assert stored.timestamp is not None


def test_recommendation_defaults_and_feedback_roundtrip(session) -> None:
    from app.db.models import Feedback, Recommendation, User

    session.add(User(id="u1", name="tester"))
    rec = Recommendation(
        id="r1",
        user_id="u1",
        title="Automate report generation",
        description="You rebuild reports manually each week.",
        category="automation",
        evidence={"friction": ["manual_process"]},
        confidence=0.8,
        potential_benefit="5 hours/month",
    )
    session.add(rec)
    session.commit()

    stored = session.get(Recommendation, "r1")
    assert stored is not None
    assert stored.status == "new"
    assert stored.dismissed_reason is None

    feedback = Feedback(
        id="f1",
        recommendation_id="r1",
        user_id="u1",
        rating="useful",
        comment="Helped a lot",
    )
    session.add(feedback)
    session.commit()
    assert session.get(Feedback, "f1") is not None


def test_behavior_profile_and_workflow_roundtrip(session) -> None:
    from app.db.models import BehaviorProfile, User, WorkflowPattern

    session.add(User(id="u1", name="tester"))
    profile = BehaviorProfile(
        id="p1",
        user_id="u1",
        interests=["Development"],
        workflows=["wf1"],
        pain_points=[{"type": "excessive_switching"}],
        friction_score=0.65,
        profile_data={"top_apps": ["code.exe"]},
    )
    workflow = WorkflowPattern(
        id="wf1",
        user_id="u1",
        name="Development Loop",
        sequence=["code.exe", "chrome.exe", "code.exe"],
        frequency=52,
        consistency=0.87,
        confidence=0.91,
    )
    session.add(profile)
    session.add(workflow)
    session.commit()

    stored_profile = session.get(BehaviorProfile, "p1")
    assert stored_profile is not None
    assert stored_profile.active is True
    assert stored_profile.interests == ["Development"]

    stored_wf = session.get(WorkflowPattern, "wf1")
    assert stored_wf is not None
    assert stored_wf.sequence == ["code.exe", "chrome.exe", "code.exe"]
