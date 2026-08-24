"""Data ownership endpoints: export everything, or delete everything."""

from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends
from sqlmodel import Session, select

from app.api.v1.onboarding import current_user_id
from app.db.connection import get_session
from app.db.models import (
    ActivityEvent,
    BehaviorProfile,
    BrowserEvent,
    Feedback,
    Recommendation,
    User,
    WorkflowPattern,
)
from datetime import datetime

router = APIRouter(tags=["data"])

SessionDep = Annotated[Session, Depends(get_session)]
UserIdDep = Annotated[str, Depends(current_user_id)]

# Deletion order respects foreign keys (children before parents).
_TABLES_IN_DELETE_ORDER = [
    Feedback,
    Recommendation,
    BehaviorProfile,
    WorkflowPattern,
    BrowserEvent,
    ActivityEvent,
    User,
]


def _iso(value: object) -> object:
    """Make datetimes JSON-safe during export."""
    if isinstance(value, datetime):
        return value.isoformat()
    return value


@router.post("/export")
def export_data(session: SessionDep) -> dict:
    """Export all stored data as JSON (user-owned data, rule 9)."""
    export: dict[str, list] = {}
    for model in _TABLES_IN_DELETE_ORDER:
        table = model.__tablename__  # type: ignore[attr-defined]
        rows = session.exec(select(model)).all()
        export[table] = [
            {
                column: _iso(getattr(row, column))
                for column in row.__dict__
                if not column.startswith("_")
            }
            for row in rows
        ]
    return export


@router.delete("/data")
def delete_all_data(session: SessionDep) -> dict:
    """Permanently delete every stored row across all tables."""
    deleted: dict[str, int] = {}
    for model in _TABLES_IN_DELETE_ORDER:
        rows = session.exec(select(model)).all()
        for row in rows:
            session.delete(row)
        session.commit()
        deleted[model.__tablename__] = len(rows)  # type: ignore[attr-defined]
    return {"status": "deleted", "counts": deleted}
