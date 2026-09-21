"""One-time exact-duplicate cleanup in init_db (recommendations + insights)."""

from datetime import datetime, timedelta, timezone
from uuid import uuid4

from sqlmodel import Session, select

from app.db import connection as db_connection
from app.db.models import Feedback, Insight, Recommendation


def _utcnow() -> datetime:
    return datetime.now(timezone.utc).replace(tzinfo=None)


def _recommendation(
    session: Session,
    title: str,
    status: str = "new",
    created_at: datetime | None = None,
) -> Recommendation:
    rec = Recommendation(
        id=str(uuid4()),
        user_id="u-1",
        title=title,
        description="D",
        category="automation",
        evidence=[],
        confidence=0.5,
        potential_benefit="1 hour/month",
        status=status,
        created_at=created_at or _utcnow(),
    )
    session.add(rec)
    session.commit()
    session.refresh(rec)
    return rec


def _insight(
    session: Session,
    title: str,
    predictive: bool = False,
) -> Insight:
    row = Insight(
        id=str(uuid4()),
        user_id="u-1",
        title=title,
        description="D",
        category="automation",
        evidence_ref=[],
        predictive=predictive,
    )
    session.add(row)
    session.commit()
    return row


class TestDedupeMigration:
    def test_new_duplicates_collapse_to_earliest(self, engine) -> None:
        with Session(engine) as session:
            base = _utcnow() - timedelta(days=2)
            for day in range(3):
                _recommendation(
                    session, "Same Title", created_at=base + timedelta(days=day)
                )
        db_connection.init_db(engine)
        with Session(engine) as session:
            rows = session.exec(
                select(Recommendation).where(
                    Recommendation.title == "Same Title"
                )
            ).all()
            assert len(rows) == 1
            assert rows[0].created_at == base

    def test_accepted_and_rated_rows_survive(self, engine) -> None:
        with Session(engine) as session:
            base = _utcnow() - timedelta(days=2)
            rated = _recommendation(session, "Rated", created_at=base)
            rated_id = rated.id
            session.add(
                Feedback(
                    id=str(uuid4()),
                    recommendation_id=rated_id,
                    user_id="u-1",
                    rating="useful",
                )
            )
            session.commit()
            _recommendation(
                session, "Rated", created_at=base + timedelta(days=1)
            )
            # Live-DB shape: actionable new row oldest, accepted newest.
            _recommendation(
                session, "Accepted One", created_at=base
            )
            _recommendation(
                session, "Accepted One", status="accepted",
                created_at=base + timedelta(days=1),
            )
        db_connection.init_db(engine)
        with Session(engine) as session:
            rated_rows = session.exec(
                select(Recommendation).where(Recommendation.title == "Rated")
            ).all()
            # Newer dupe collapses into the feedback-linked earliest survivor.
            assert len(rated_rows) == 1
            assert rated_rows[0].id == rated_id
            accepted_rows = session.exec(
                select(Recommendation).where(
                    Recommendation.title == "Accepted One"
                )
            ).all()
            assert {row.status for row in accepted_rows} == {"accepted", "new"}

    def test_insight_dupes_collapse_per_predictive_flag(
        self, engine
    ) -> None:
        with Session(engine) as session:
            _insight(session, "Same Insight")
            _insight(session, "Same Insight")
            _insight(session, "Same Insight", predictive=True)
        db_connection.init_db(engine)
        with Session(engine) as session:
            rows = session.exec(
                select(Insight).where(Insight.title == "Same Insight")
            ).all()
            assert len(rows) == 2
            assert {row.predictive for row in rows} == {False, True}

    def test_clean_database_loses_nothing(self, engine) -> None:
        with Session(engine) as session:
            _recommendation(session, "Only One")
            _insight(session, "Only Insight")
        db_connection.init_db(engine)
        with Session(engine) as session:
            assert (
                len(
                    session.exec(
                        select(Recommendation).where(
                            Recommendation.title == "Only One"
                        )
                    ).all()
                )
                == 1
            )
            assert (
                len(
                    session.exec(
                        select(Insight).where(
                            Insight.title == "Only Insight"
                        )
                    ).all()
                )
                == 1
            )
