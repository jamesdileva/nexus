"""Window analyzer collector.

Captures the foreground window title alongside the owning application and
stores a ``window_change`` event whenever the (application, title) pair
changes. Unchanged observations are not re-recorded, keeping the event table
proportional to actual context switches rather than the 1-second poll rate.

Windows implementation reuses the ``win32gui``/``psutil`` helpers defined in
``application_monitor``; on non-Windows or headless environments those
helpers return ``None`` and no event is stored.
"""

from __future__ import annotations

import logging
from datetime import datetime
from typing import Callable, Optional

from sqlmodel import Session

from app.repositories.activity import ActivityEventCreate, ActivityRepository
from app.services.collector.application_monitor import _utcnow
from app.services.collector import application_monitor as monitor

logger = logging.getLogger(__name__)


class WindowAnalyzer:
    """Records window-title context switches from foreground observations."""

    def __init__(
        self,
        db_session: Session,
        user_id: str,
        *,
        now_fn: Callable[[], datetime] = _utcnow,
    ) -> None:
        self.session = db_session
        self.user_id = user_id
        self._now = now_fn
        self._last_application: Optional[str] = None
        self._last_title: Optional[str] = None

    def analyze(self) -> None:
        """Capture the current window title; store an event on change."""
        application = monitor.get_active_process_name()
        title = monitor.get_active_window_title()
        if application is None and title is None:
            return
        if (application, title) == (self._last_application, self._last_title):
            return
        event = ActivityEventCreate(
            user_id=self.user_id,
            event_type="window_change",
            application=application or "unknown",
            window_title=title,
            timestamp=self._now(),
        )
        ActivityRepository(self.session).create_event(event)
        self._last_application = application
        self._last_title = title
        logger.debug(
            "Recorded window change: app=%s title=%r", application, title
        )
