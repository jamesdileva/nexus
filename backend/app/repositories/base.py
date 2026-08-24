"""Shared repository plumbing: session management."""

from __future__ import annotations

from sqlmodel import Session


class BaseRepository:
    """Base class giving repositories access to a database session."""

    def __init__(self, session: Session) -> None:
        self.session = session
