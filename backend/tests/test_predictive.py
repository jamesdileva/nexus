"""Sprint 28 tests: PredictiveInsightsService, KnowledgeGraphService, insights API."""

from datetime import datetime, timedelta, timezone
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, inspect
from sqlmodel import Session

from app.db import connection as db_connection
from app.db.connection import get_session
from app.db.models import BehaviorProfile, Insight, WorkflowPattern
from app.main import app
from app.repositories.activity import ActivityEventCreate, ActivityRepository
from app.repositories.behavior import BehaviorRepository
from app.repositories.insights import InsightCreate, InsightRepository
from app.services.analysis.knowledge_graph import KnowledgeGraphService
from app.services.analysis.predictive_insights import PredictiveInsightsService


def _utcnow() -> datetime:
    return datetime.now(timezone.utc).replace(tzinfo=None)


def _focus(
    user_id: str,
    application: str,
    timestamp: datetime,
    duration_ms: int = 600_000,
) -> ActivityEventCreate:
    return ActivityEventCreate(
        user_id=user_id,
        event_type="app_focus",
        application=application,
        duration_ms=duration_ms,
        timestamp=timestamp,
    )


def _seed_daily_starts(
    session: Session,
    user_id: str,
    application: str,
    start_hours: list[int],
) -> None:
    """One first-focus at the given hour per day plus later same-day noise."""
    events: list[ActivityEventCreate] = []
    for offset in range(1, len(start_hours) + 1):
        day = (_utcnow() - timedelta(days=offset)).replace(
            minute=0, second=0, microsecond=0
        )
        events.append(
            _focus(user_id, application, day.replace(hour=start_hours[offset - 1]))
        )
        noise_hour = min(start_hours[offset - 1] + 3, 23)
        if noise_hour != start_hours[offset - 1]:
            events.append(
                _focus(user_id, application, day.replace(hour=noise_hour))
            )
    # Filler activity on only two days stays below MIN_DISTINCT_DAYS so the
    # filler app itself never becomes a predicted pattern.
    for offset in (len(start_hours) + 1, len(start_hours) + 2):
        day = (_utcnow() - timedelta(days=offset)).replace(
            hour=12, minute=0, second=0, microsecond=0
        )
        events.append(_focus(user_id, "other_app.exe", day))
    ActivityRepository(session).bulk_create(events)


class TestInsightColumns:
    def test_new_insight_defaults_are_historical(self, session):
        insight = Insight(id="i-1", user_id="u-1", title="t", description="d", category="automation")
        assert insight.confidence == 0.0
        assert insight.predictive is False

    def test_create_persists_predictive_fields(self, session):
        created = InsightRepository(session).create(
            InsightCreate(
                user_id="u-1",
                title="pred",
                description="d",
                category="automation",
                confidence=0.7,
                predictive=True,
            )
        )
        stored = session.get(Insight, created.id)
        assert stored.predictive is True
        assert stored.confidence == pytest.approx(0.7)


class TestInsightRepositoryFiltering:
    def _seed_pair(self, session):
        repo = InsightRepository(session)
        repo.create(
            InsightCreate(
                user_id="u-1",
                title="past",
                description="d",
                category="app_idea",
                evidence_ref=["e"],
            )
        )
        repo.create(
            InsightCreate(
                user_id="u-1",
                title="future",
                description="d",
                category="automation",
                predictive=True,
                confidence=0.5,
            )
        )

    def test_default_returns_all_insights_newest_first(self, session):
        self._seed_pair(session)
        rows = InsightRepository(session).get_multi("u-1")
        assert [row.title for row in rows] == ["future", "past"]

    def test_predictive_filter_true_and_false(self, session):
        self._seed_pair(session)
        repo = InsightRepository(session)
        predictive = repo.get_multi("u-1", predictive=True)
        historical = repo.get_multi("u-1", predictive=False)
        assert [row.title for row in predictive] == ["future"]
        assert all(row.predictive for row in predictive)
        assert [row.title for row in historical] == ["past"]

    def test_existing_titles_scopes_to_user(self, session):
        self._seed_pair(session)
        repo = InsightRepository(session)
        assert repo.existing_titles("u-1") == {"past", "future"}
        assert repo.existing_titles("u-2") == set()


class TestPredictiveInsightsService:
    def test_empty_history_yields_no_predictions(self, session):
        assert PredictiveInsightsService(session).generate_predictions("u-1") == []

    def test_clustered_start_times_become_time_triggered_prediction(self, session):
        _seed_daily_starts(session, "u-1", "code.exe", start_hours=[9, 9, 9, 9])
        generated = PredictiveInsightsService(session).generate_predictions("u-1")
        assert len(generated) == 1
        insight = generated[0]
        assert insight.predictive is True
        assert 0.0 < insight.confidence <= 1.0
        assert insight.evidence_ref
        assert "code.exe" in insight.title
        assert "09:00" in insight.description
        assert insight.category == "automation"
        assert insight.user_id == "u-1"

    def test_scattered_start_times_do_not_predict(self, session):
        _seed_daily_starts(session, "u-1", "code.exe", start_hours=[6, 11, 16, 21])
        assert PredictiveInsightsService(session).generate_predictions("u-1") == []

    def test_generation_is_idempotent_by_title(self, session):
        _seed_daily_starts(session, "u-1", "code.exe", start_hours=[9, 9, 9, 9])
        service = PredictiveInsightsService(session)
        first = service.generate_predictions("u-1")
        second = service.generate_predictions("u-1")
        assert len(first) == 1
        assert second == []
        assert len(InsightRepository(session).get_multi("u-1")) == 1

    def test_predictions_are_scoped_to_the_target_user(self, session):
        _seed_daily_starts(session, "u-1", "code.exe", start_hours=[9, 9, 9, 9])
        assert PredictiveInsightsService(session).generate_predictions("u-2") == []
        rows = InsightRepository(session).get_multi("u-1")
        assert all(row.user_id == "u-1" for row in rows)


@pytest.fixture(name="graph_data")
def fixture_graph_data(session):
    behavior = BehaviorRepository(session)
    workflow = WorkflowPattern(
        id="wf-1",
        name="Dev Flow",
        sequence=["code.exe", "slack.exe"],
        user_id="u-1",
        frequency=12,
        consistency=0.9,
        confidence=0.8,
    )
    behavior.save_workflow(workflow)
    activity = ActivityRepository(session)
    day = _utcnow().replace(hour=9, minute=0, second=0, microsecond=0)
    activity.bulk_create([_focus("u-1", "code.exe", day)])
    profile = BehaviorProfile(
        id="bp-1",
        user_id="u-1",
        interests=["Development"],
        workflows=["wf-1"],
        pain_points=[
            {
                "type": "excessive_switching",
                "severity": "high",
                "count": 14,
                "context": "code.exe <-> other_app.exe (14 switches/hour)",
                "threshold": 10,
            }
        ],
        profile_data={},
        generated_at=_utcnow(),
    )
    behavior.save_profile(profile)
    return KnowledgeGraphService(session).build_graph("u-1")


class TestKnowledgeGraphService:
    def test_empty_user_builds_empty_graph(self, session):
        graph = KnowledgeGraphService(session).build_graph("ghost")
        assert graph["nodes"] == []
        assert graph["edges"] == []
        assert graph["generated_at"]

    def test_graph_contains_app_workflow_friction_nodes_sorted(self, graph_data):
        nodes = {node["id"]: node for node in graph_data["nodes"]}
        assert "app:code.exe" in nodes
        assert "app:slack.exe" in nodes
        assert "workflow:wf-1" in nodes
        assert any(node_id.startswith("friction:") for node_id in nodes)
        types = {nodes["workflow:wf-1"]["type"], nodes["app:code.exe"]["type"]}
        assert types == {"workflow", "app"}
        ids = [node["id"] for node in graph_data["nodes"]]
        assert ids == sorted(ids)

    def test_workflow_sequence_creates_involves_edges(self, graph_data):
        edges = {
            (edge["source"], edge["target"]): edge["relation"]
            for edge in graph_data["edges"]
        }
        assert edges[("workflow:wf-1", "app:code.exe")] == "involves"
        assert edges[("workflow:wf-1", "app:slack.exe")] == "involves"

    def test_friction_context_links_to_named_app_node(self, graph_data):
        friction_edges = [
            edge
            for edge in graph_data["edges"]
            if edge["source"].startswith("friction:")
        ]
        assert friction_edges == [
            {
                "source": "friction:0:excessive_switching",
                "target": "app:code.exe",
                "relation": "affects",
            }
        ]

    def test_relationships_return_focus_plus_neighbors_only(self, session):
        behavior = BehaviorRepository(session)
        behavior.save_workflow(
            WorkflowPattern(
                id="wf-solo",
                name="Solo",
                sequence=["solo.exe"],
                user_id="u-1",
                frequency=5,
            )
        )
        service = KnowledgeGraphService(session)
        subgraph = service.get_relationships("u-1", "workflow:wf-solo")
        assert {node["id"] for node in subgraph["nodes"]} == {
            "workflow:wf-solo",
            "app:solo.exe",
        }
        assert all(
            "workflow:wf-solo" in (edge["source"], edge["target"])
            for edge in subgraph["edges"]
        )

    def test_unknown_node_raises_value_error(self, session):
        with pytest.raises(ValueError):
            KnowledgeGraphService(session).get_relationships("u-1", "app:none.exe")


class TestLegacyInsightsMigration:
    def test_init_db_adds_predictive_columns_to_existing_insights(self, tmp_path):
        db_path = tmp_path / "legacy.db"
        legacy_engine = create_engine(
            f"sqlite:///{db_path}",
            connect_args={"check_same_thread": False},
        )
        with legacy_engine.begin() as conn:
            conn.exec_driver_sql(
                "CREATE TABLE insights ("
                "id VARCHAR NOT NULL PRIMARY KEY,"
                " user_id VARCHAR NOT NULL,"
                " title VARCHAR NOT NULL,"
                " description VARCHAR NOT NULL,"
                " category VARCHAR NOT NULL,"
                " evidence_ref JSON,"
                " created_at DATETIME NOT NULL)"
            )
            conn.exec_driver_sql(
                "INSERT INTO insights (id, user_id, title, description,"
                " category, created_at)"
                " VALUES ('legacy-i', 'u-1', 'old', 'd', 'app_idea',"
                " '2026-08-01T00:00:00')"
            )

        db_connection.init_db(legacy_engine)

        columns = {column["name"] for column in inspect(legacy_engine).get_columns("insights")}
        assert {"confidence", "predictive"} <= columns
        with Session(legacy_engine) as session:
            row = session.get(Insight, "legacy-i")
            assert row is not None
            assert row.confidence == pytest.approx(0.0)
            assert row.predictive is False

        legacy_engine.dispose()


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
    response = client.post("/api/v1/onboarding/complete")
    assert response.status_code == 200
    return client


class TestPredictiveAPI:
    def test_insights_list_exposes_confidence_and_predictive(self, onboarded_client, engine):
        with Session(engine) as request_session:
            InsightRepository(request_session).create(
                InsightCreate(
                    user_id=find_user_id(request_session),
                    title="future",
                    description="d",
                    category="automation",
                    predictive=True,
                    confidence=0.6,
                )
            )
        response = onboarded_client.get("/api/v1/analysis/insights")
        assert response.status_code == 200
        entry = response.json()["insights"][0]
        assert entry["predictive"] is True
        assert entry["confidence"] == pytest.approx(0.6)

    def test_predictive_endpoint_filters_historical_out(self, onboarded_client, engine):
        with Session(engine) as request_session:
            user_id = find_user_id(request_session)
            repo = InsightRepository(request_session)
            repo.create(
                InsightCreate(user_id=user_id, title="past", description="d", category="app_idea")
            )
            repo.create(
                InsightCreate(
                    user_id=user_id, title="future", description="d", category="automation", predictive=True
                )
            )
        response = onboarded_client.get("/api/v1/analysis/insights/predictive")
        assert response.status_code == 200
        body = response.json()
        assert [entry["title"] for entry in body["insights"]] == ["future"]
        assert body["total"] == 1

    def test_generate_predictions_endpoint_round_trip(self, onboarded_client, engine):
        with Session(engine) as request_session:
            user_id = find_user_id(request_session)
            _seed_daily_starts(request_session, user_id, "code.exe", start_hours=[9, 9, 9, 9])
        response = onboarded_client.post("/api/v1/analysis/generate-predictions")
        assert response.status_code == 200
        assert response.json()["generated"] >= 1
        listing = onboarded_client.get("/api/v1/analysis/insights/predictive").json()
        assert listing["total"] >= 1
        assert listing["insights"][0]["confidence"] > 0

    def test_generate_predictions_empty_history_is_ok(self, onboarded_client):
        response = onboarded_client.post("/api/v1/analysis/generate-predictions")
        assert response.status_code == 200
        assert response.json() == {"generated": 0, "insights": []}

    def test_knowledge_graph_endpoint_shape(self, onboarded_client, engine):
        with Session(engine) as request_session:
            user_id = find_user_id(request_session)
            BehaviorRepository(request_session).save_workflow(
                WorkflowPattern(
                    id=str(uuid4()),
                    name="Dev Flow",
                    sequence=["code.exe"],
                    user_id=user_id,
                    frequency=7,
                )
            )
        response = onboarded_client.get("/api/v1/analysis/knowledge-graph")
        assert response.status_code == 200
        body = response.json()
        assert body["generated_at"]
        node_types = {node["type"] for node in body["nodes"]}
        assert "workflow" in node_types
        assert all(set(node) == {"id", "type", "label", "weight"} for node in body["nodes"])
        assert all(set(edge) == {"source", "target", "relation"} for edge in body["edges"])


def find_user_id(session: Session) -> str:
    from app.api.v1.onboarding import find_default_user

    user = find_default_user(session)
    assert user is not None
    return user.id
