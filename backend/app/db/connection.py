"""SQLite connection management for Nexus (local-only storage)."""

from __future__ import annotations

import os
from pathlib import Path
from typing import Iterator, Optional

from sqlalchemy.engine import Engine
from sqlmodel import Session, SQLModel, create_engine

_DEFAULT_DB_DIR = Path(__file__).resolve().parents[2] / "data"

_engine: Optional[Engine] = None


def get_database_path() -> Path:
    """Return the configured SQLite database file path.

    Override with the NEXUS_DB_PATH environment variable.
    """
    return Path(os.environ.get("NEXUS_DB_PATH") or (_DEFAULT_DB_DIR / "nexus.db"))


def get_engine() -> Engine:
    """Return the singleton engine, creating it on first use."""
    global _engine
    if _engine is None:
        db_path = get_database_path()
        db_path.parent.mkdir(parents=True, exist_ok=True)
        _engine = create_engine(
            f"sqlite:///{db_path}",
            echo=False,
            connect_args={"check_same_thread": False},
        )
    return _engine


def reset_engine() -> None:
    """Dispose and clear the cached engine (tests/reconfiguration)."""
    global _engine
    if _engine is not None:
        _engine.dispose()
        _engine = None


def init_db(engine: Optional[Engine] = None) -> None:
    """Create all tables and add columns missing from older database files."""
    from app.db import models  # noqa: F401  (registers tables on metadata)

    target = engine or get_engine()
    SQLModel.metadata.create_all(target)
    _ensure_columns(target)
    _dedupe_titles(target)


# Columns introduced after the initial schema; applied to existing SQLite
# files via ALTER TABLE (create_all never alters existing tables).
_SCHEMA_MIGRATIONS: dict[str, dict[str, str]] = {
    "users": {
        "permissions": "JSON",
        "observation_days": "INTEGER NOT NULL DEFAULT 14",
        "ai_enabled": "BOOLEAN NOT NULL DEFAULT 1",
        "ai_model": "TEXT NOT NULL DEFAULT 'qwen2.5:7b-instruct'",
    },
    "insights": {
        "confidence": "REAL NOT NULL DEFAULT 0",
        "predictive": "BOOLEAN NOT NULL DEFAULT 0",
    },
}


def _ensure_columns(engine: Engine) -> None:
    """Add columns introduced after a database file was created."""
    with engine.connect() as conn:
        for table, columns in _SCHEMA_MIGRATIONS.items():
            rows = conn.exec_driver_sql(f"PRAGMA table_info({table})")
            existing = {str(row[1]) for row in rows}
            if not existing:
                continue  # Table does not exist yet; create_all made it fresh.
            for column, ddl in columns.items():
                if column not in existing:
                    conn.exec_driver_sql(
                        f"ALTER TABLE {table} ADD COLUMN {column} {ddl}"
                    )
        conn.commit()


def _dedupe_titles(engine: Engine) -> None:
    """One-time cleanup of exact-duplicate titles from pre-guard runs.

    Older generators could persist several identical titles in one pass.
    Keeps the earliest row per (user_id, title) and deletes only newer
    `new`-status rows with no linked feedback, so rated, dismissed, and
    accepted rows (and anything the user reacted to) always survive.
    Idempotent: a clean database loses nothing.
    """
    with engine.connect() as conn:
        tables = {
            str(row[0])
            for row in conn.exec_driver_sql(
                "SELECT name FROM sqlite_master WHERE type='table'"
            )
        }
        if {"recommendations", "feedback"}.issubset(tables):
            conn.exec_driver_sql(
                "DELETE FROM recommendations WHERE id IN ("
                " SELECT r.id FROM recommendations r"
                " WHERE r.status = 'new'"
                " AND NOT EXISTS (SELECT 1 FROM feedback f"
                " WHERE f.recommendation_id = r.id)"
                " AND r.rowid NOT IN (SELECT MIN(rowid) FROM recommendations"
                " GROUP BY user_id, title)"
                ")"
            )
        if "insights" in tables:
            conn.exec_driver_sql(
                "DELETE FROM insights WHERE rowid NOT IN ("
                " SELECT MIN(rowid) FROM insights"
                " GROUP BY user_id, title, predictive)"
            )
        conn.commit()


def get_session() -> Iterator[Session]:
    """FastAPI dependency yielding a database session."""
    with Session(get_engine()) as session:
        yield session
