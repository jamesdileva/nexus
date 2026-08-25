"""Application monitor collector.

Watches the foreground application and records an ``app_focus`` event each
time the user switches applications, carrying the duration of the previous
focus period. Focus periods separated by more than ``SESSION_GAP`` of no
observed activity are split into separate sessions (the recorded duration is
capped at the gap boundary).

Windows implementation uses ``win32gui``/``win32process`` to resolve the
foreground window's process id and ``psutil`` for the process name. On any
transient OS error the helpers return ``None`` and the cycle is skipped, so a
failing query never crashes collection.
"""

from __future__ import annotations

import asyncio
import logging
import time
from datetime import datetime, timedelta, timezone
from typing import Callable, Optional

from sqlmodel import Session

from app.api.v1.onboarding import find_default_user
from app.db.connection import get_engine
from app.db.models import ActivityEvent, User  # noqa: F401 (User re-exported for typing)
from app.repositories.activity import ActivityEventCreate, ActivityRepository
from app.services.collector.browser_collector import BrowserCollector

try:  # Windows-only active window tracking (sanctioned by Master Architecture §8)
    import psutil
    import win32gui
    import win32process
except ImportError:  # non-Windows or not-yet-installed environments
    psutil = None  # type: ignore[assignment]
    win32gui = None  # type: ignore[assignment]
    win32process = None  # type: ignore[assignment]

logger = logging.getLogger(__name__)

POLL_INTERVAL_SECONDS = 1.0
SESSION_GAP = timedelta(minutes=30)
BROWSER_IMPORT_INTERVAL_SECONDS = 300.0


def _utcnow() -> datetime:
    """Current UTC time as a naive datetime (SQLite-friendly)."""
    return datetime.now(timezone.utc).replace(tzinfo=None)


def get_active_window_title() -> Optional[str]:
    """Title of the foreground window, or None when unavailable/empty."""
    if win32gui is None:
        return None
    try:
        hwnd = win32gui.GetForegroundWindow()
        title = win32gui.GetWindowText(hwnd) if hwnd else ""
    except Exception as exc:  # transient win32 errors must not kill polling
        logger.debug("Failed to read foreground window title: %s", exc)
        return None
    return title or None


def get_active_process_name() -> Optional[str]:
    """Process name owning the foreground window, or None when unavailable."""
    if win32gui is None or win32process is None or psutil is None:
        return None
    try:
        hwnd = win32gui.GetForegroundWindow()
        if not hwnd:
            return None
        _, pid = win32process.GetWindowThreadProcessId(hwnd)
        return psutil.Process(pid).name()
    except Exception as exc:  # window may vanish between query steps
        logger.debug("Failed to resolve foreground process name: %s", exc)
        return None


class ApplicationMonitor:
    """Records application-focus events from foreground-window observations.

    Instances hold focus state across polls; the database session is supplied
    per ``poll()`` call so one long-lived monitor can write through short-lived
    sessions.
    """

    def __init__(
        self,
        user_id: str,
        *,
        now_fn: Callable[[], datetime] = _utcnow,
    ) -> None:
        self.user_id = user_id
        self._now = now_fn
        self._last_active_app: Optional[str] = None
        self._last_focus_time: Optional[datetime] = None

    def poll(self, db_session: Session) -> None:
        """Observe the active application once; store an event on switch/gap."""
        now = self._now()
        active_app = self._get_active_application()
        switched = active_app != self._last_active_app
        gapped = (
            self._last_focus_time is not None
            and now - self._last_focus_time >= SESSION_GAP
        )
        if switched or gapped:
            self._record_app_switch(db_session, now)
            self._last_active_app = active_app
            self._last_focus_time = now

    def _get_active_application(self) -> Optional[str]:
        """Process name of the active window (psutil + pywin32 on Windows)."""
        return get_active_process_name()

    def _record_app_switch(self, db_session: Session, now: datetime) -> None:
        """Store the previous focus period, capped at the session-gap boundary."""
        if self._last_active_app is None or self._last_focus_time is None:
            return
        end = min(now, self._last_focus_time + SESSION_GAP)
        duration_ms = int((end - self._last_focus_time).total_seconds() * 1000)
        event = ActivityEventCreate(
            user_id=self.user_id,
            event_type="app_focus",
            application=self._last_active_app,
            duration_ms=duration_ms,
            timestamp=self._last_focus_time,
        )
        ActivityRepository(db_session).create_event(event)


async def run_collection_loop(interval_seconds: float = POLL_INTERVAL_SECONDS) -> None:
    """Background task: run one collection cycle every interval until cancelled.

    Collector instances persist across cycles so focus/title state survives;
    only the database session is opened per cycle. The default local user is
    resolved on every cycle; before onboarding has run there is nothing to
    attribute events to, so cycles are skipped. Any error in a single cycle is
    logged and swallowed so collection keeps running.

    In addition to the per-cycle app-focus/window polling, browser history
    metadata (visits, bookmarks) is imported every
    ``BROWSER_IMPORT_INTERVAL_SECONDS`` — an immediate first pass so browser
    entries appear right after onboarding, then a low-frequency refresh.
    Import failures are logged and retried after a full interval, keeping the
    1 s focus polling unaffected.
    """
    monitor: Optional[ApplicationMonitor] = None
    analyzer: Optional[WindowAnalyzer] = None
    browser_collector: Optional[BrowserCollector] = None
    last_browser_import: Optional[float] = None
    while True:
        try:
            from app.services.collector.window_analyzer import WindowAnalyzer

            with Session(get_engine()) as db:
                user = find_default_user(db)
                if user is not None:
                    if monitor is None or monitor.user_id != user.id:
                        monitor = ApplicationMonitor(user.id)
                    if analyzer is None or analyzer.user_id != user.id:
                        analyzer = WindowAnalyzer(user.id)
                    if browser_collector is None or browser_collector.user_id != user.id:
                        browser_collector = BrowserCollector(user.id)
                    monitor.poll(db)
                    analyzer.analyze(db)
                    now_monotonic = time.monotonic()
                    if (
                        last_browser_import is None
                        or now_monotonic - last_browser_import
                        >= BROWSER_IMPORT_INTERVAL_SECONDS
                    ):
                        last_browser_import = now_monotonic
                        try:
                            browser_collector.collect(db)
                        except Exception:
                            logger.exception("Browser metadata import failed")
        except asyncio.CancelledError:
            raise
        except Exception:
            logger.exception("Activity collection cycle failed")
        await asyncio.sleep(interval_seconds)
