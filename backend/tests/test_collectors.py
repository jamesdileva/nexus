"""Sprint 6 tests: application monitor and window analyzer collectors."""

import asyncio
from datetime import datetime, timedelta, timezone

import pytest
from sqlmodel import select

from app.db.models import ActivityEvent, User
from app.services.collector import application_monitor as am
from app.services.collector.application_monitor import (
    SESSION_GAP,
    ApplicationMonitor,
    get_active_process_name,
    get_active_window_title,
)
from app.services.collector.window_analyzer import WindowAnalyzer


def _utcnow() -> datetime:
    return datetime.now(timezone.utc).replace(tzinfo=None)


@pytest.fixture(name="user")
def fixture_user(session) -> User:
    user = User(id="u-1", name="Tester")
    session.add(user)
    session.commit()
    session.refresh(user)
    return user


def _stored_events(session) -> list[ActivityEvent]:
    return list(session.exec(select(ActivityEvent)).all())


class FixedStepClock:
    """Deterministic now_fn advancing through a scripted sequence."""

    def __init__(self, start: datetime):
        self._sequence = [start]
        self._index = 0

    def advance(self, delta: timedelta) -> None:
        self._sequence.append(self._sequence[-1] + delta)

    def __call__(self) -> datetime:
        value = self._sequence[min(self._index, len(self._sequence) - 1)]
        self._index += 1
        return value


# ---------------------------------------------------------------------------
# Module-level win32 helpers
# ---------------------------------------------------------------------------


class _FakeWin32Gui:
    @staticmethod
    def GetForegroundWindow():
        return 4242

    @staticmethod
    def GetWindowText(hwnd):
        return "report.docx - Word"


class _FakeWin32Process:
    @staticmethod
    def GetWindowThreadProcessId(hwnd):
        return (1, hwnd)


class _FakePsutil:
    class Process:
        def __init__(self, pid):
            self.pid = pid

        def name(self):
            return "winword.exe"


def test_helpers_resolve_process_and_title(monkeypatch):
    monkeypatch.setattr(am, "win32gui", _FakeWin32Gui)
    monkeypatch.setattr(am, "win32process", _FakeWin32Process)
    monkeypatch.setattr(am, "psutil", _FakePsutil)
    assert get_active_window_title() == "report.docx - Word"
    assert get_active_process_name() == "winword.exe"


def test_helpers_return_none_when_unavailable(monkeypatch):
    monkeypatch.setattr(am, "win32gui", None)
    assert get_active_window_title() is None
    assert get_active_process_name() is None


def test_helpers_survive_os_errors(monkeypatch):
    def boom():
        raise OSError("window vanished")

    monkeypatch.setattr(am, "win32gui", type("W", (), {"GetForegroundWindow": staticmethod(boom)}))
    assert get_active_window_title() is None
    assert get_active_process_name() is None


# ---------------------------------------------------------------------------
# ApplicationMonitor.poll()
# ---------------------------------------------------------------------------


def test_first_poll_observes_without_event(session, user, monkeypatch):
    clock = FixedStepClock(_utcnow())
    monkeypatch.setattr(am, "get_active_process_name", lambda: "code.exe")
    monitor = ApplicationMonitor(user.id, now_fn=clock)

    monitor.poll(session)

    assert _stored_events(session) == []
    assert monitor._last_active_app == "code.exe"
    assert monitor._last_focus_time is not None


def test_same_app_poll_records_nothing(session, user, monkeypatch):
    start = _utcnow()
    clock = FixedStepClock(start)
    clock.advance(timedelta(seconds=5))
    monkeypatch.setattr(am, "get_active_process_name", lambda: "code.exe")
    monitor = ApplicationMonitor(user.id, now_fn=clock)

    monitor.poll(session)
    monitor.poll(session)

    assert _stored_events(session) == []


def test_app_switch_records_previous_duration(session, user, monkeypatch):
    start = _utcnow()
    clock = FixedStepClock(start)
    clock.advance(timedelta(seconds=10))
    apps = iter(["code.exe", "code.exe", "chrome.exe"])
    monkeypatch.setattr(am, "get_active_process_name", lambda: next(apps))
    monitor = ApplicationMonitor(user.id, now_fn=clock)

    monitor.poll(session)
    monitor.poll(session)
    monitor.poll(session)

    events = _stored_events(session)
    assert len(events) == 1
    event = events[0]
    assert event.user_id == user.id
    assert event.event_type == "app_focus"
    assert event.application == "code.exe"
    assert event.duration_ms == 10_000
    assert event.timestamp == start


def test_session_gap_splits_and_caps_duration(session, user, monkeypatch):
    start = _utcnow()
    clock = FixedStepClock(start)
    clock.advance(SESSION_GAP + timedelta(minutes=1))
    apps = iter(["code.exe", "code.exe", "code.exe"])
    monkeypatch.setattr(am, "get_active_process_name", lambda: next(apps))
    monitor = ApplicationMonitor(user.id, now_fn=clock)

    monitor.poll(session)
    monitor.poll(session)

    events = sorted(_stored_events(session), key=lambda e: e.timestamp)
    assert len(events) == 1
    assert events[0].application == "code.exe"
    assert events[0].duration_ms == int(SESSION_GAP.total_seconds() * 1000)


# ---------------------------------------------------------------------------
# WindowAnalyzer.analyze()
# ---------------------------------------------------------------------------


def test_analyze_captures_title_once_per_change(session, user, monkeypatch):
    start = _utcnow()
    clock = FixedStepClock(start)
    clock.advance(timedelta(seconds=2))
    observations = [
        ("winword.exe", "report.docx - Word"),
        ("winword.exe", "report.docx - Word"),
        ("winword.exe", "budget.xlsx - Excel"),
    ]
    state = {"i": 0}

    def fake_pair():
        pair = observations[min(state["i"], len(observations) - 1)]
        state["i"] += 1
        return pair

    monkeypatch.setattr(
        am, "get_active_process_name", lambda: fake_pair()[0]
    )
    monkeypatch.setattr(
        am, "get_active_window_title", lambda: fake_pair()[1]
    )
    analyzer = WindowAnalyzer(user.id, now_fn=clock)

    analyzer.analyze(session)
    analyzer.analyze(session)
    analyzer.analyze(session)

    events = _stored_events(session)
    assert [e.window_title for e in events] == ["report.docx - Word", "budget.xlsx - Excel"]
    assert all(e.event_type == "window_change" for e in events)
    assert all(e.application == "winword.exe" for e in events)


def test_analyze_skips_when_nothing_observable(session, user, monkeypatch):
    monkeypatch.setattr(am, "get_active_process_name", lambda: None)
    monkeypatch.setattr(am, "get_active_window_title", lambda: None)
    analyzer = WindowAnalyzer(user.id, now_fn=FixedStepClock(_utcnow()))

    analyzer.analyze(session)
    analyzer.analyze(session)

    assert _stored_events(session) == []


# ---------------------------------------------------------------------------
# Background collection loop
# ---------------------------------------------------------------------------


class _RecordingBrowserCollector:
    """Test double standing in for the real profile-disk BrowserCollector."""

    def __init__(self, user_id: str):
        self.user_id = user_id
        self.calls = 0

    def collect(self, db):
        self.calls += 1
        return {"history": 0, "bookmarks": 0}


def _patch_loop_dependencies(monkeypatch) -> dict:
    """Wire fakes for find_default_user/monitors/engine; returns call counts."""
    from app.db import connection as db_connection
    from app.db.models import ActivityEvent as ActivityEventModel

    calls = {"monitor": 0}

    class _User:
        id = "u-loop"

    class _RecordingMonitor:
        def __init__(self, user_id):
            self.user_id = user_id

        def poll(self, db):
            calls["monitor"] += 1

    class _RecordingAnalyzer:
        def __init__(self, user_id):
            self.user_id = user_id

        def analyze(self, db):
            pass

    monkeypatch.setattr(am, "find_default_user", lambda db: _User())
    monkeypatch.setattr(am, "ApplicationMonitor", _RecordingMonitor)
    import app.services.collector.window_analyzer as wa

    monkeypatch.setattr(wa, "WindowAnalyzer", _RecordingAnalyzer)
    monkeypatch.setattr(db_connection, "get_engine", lambda: None)
    monkeypatch.setattr(ActivityEventModel, "__table__", ActivityEventModel.__table__, raising=False)
    return calls


@pytest.mark.anyio
async def test_collection_loop_polls_until_cancelled(monkeypatch, tmp_path):
    calls = _patch_loop_dependencies(monkeypatch)
    browser = _RecordingBrowserCollector("u-loop")
    monkeypatch.setattr(am, "BrowserCollector", lambda user_id: browser)

    task = asyncio.create_task(am.run_collection_loop(interval_seconds=0.01))
    await asyncio.sleep(0.08)
    task.cancel()
    with pytest.raises(asyncio.CancelledError):
        await task

    assert calls["monitor"] >= 1
    assert browser.calls >= 1


@pytest.mark.anyio
async def test_collection_loop_imports_browser_once_per_interval(monkeypatch):
    calls = _patch_loop_dependencies(monkeypatch)
    browser = _RecordingBrowserCollector("u-loop")
    monkeypatch.setattr(am, "BrowserCollector", lambda user_id: browser)

    original_interval = am.BROWSER_IMPORT_INTERVAL_SECONDS
    am.BROWSER_IMPORT_INTERVAL_SECONDS = 600.0
    try:
        task = asyncio.create_task(am.run_collection_loop(interval_seconds=0.01))
        await asyncio.sleep(0.1)
        task.cancel()
        with pytest.raises(asyncio.CancelledError):
            await task
    finally:
        am.BROWSER_IMPORT_INTERVAL_SECONDS = original_interval

    # First pass fires immediately; nothing else inside a long interval even
    # though focus polling ran many times.
    assert browser.calls == 1
    assert calls["monitor"] > 5


@pytest.mark.anyio
async def test_collection_loop_reimports_browser_after_interval(monkeypatch):
    calls = _patch_loop_dependencies(monkeypatch)
    browser = _RecordingBrowserCollector("u-loop")
    monkeypatch.setattr(am, "BrowserCollector", lambda user_id: browser)

    original_interval = am.BROWSER_IMPORT_INTERVAL_SECONDS
    am.BROWSER_IMPORT_INTERVAL_SECONDS = 0.04
    try:
        task = asyncio.create_task(am.run_collection_loop(interval_seconds=0.01))
        await asyncio.sleep(0.15)
        task.cancel()
        with pytest.raises(asyncio.CancelledError):
            await task
    finally:
        am.BROWSER_IMPORT_INTERVAL_SECONDS = original_interval

    assert browser.calls >= 2


@pytest.mark.anyio
async def test_collection_loop_browser_failure_does_not_stop_focus_polling(monkeypatch):
    calls = _patch_loop_dependencies(monkeypatch)

    class _FailingBrowserCollector(_RecordingBrowserCollector):
        def collect(self, db):
            self.calls += 1
            raise RuntimeError("places.sqlite locked")

    browser = _FailingBrowserCollector("u-loop")
    monkeypatch.setattr(am, "BrowserCollector", lambda user_id: browser)

    original_interval = am.BROWSER_IMPORT_INTERVAL_SECONDS
    am.BROWSER_IMPORT_INTERVAL_SECONDS = 600.0
    try:
        task = asyncio.create_task(am.run_collection_loop(interval_seconds=0.01))
        await asyncio.sleep(0.1)
        assert not task.done(), "loop died after browser import failure"
        task.cancel()
        with pytest.raises(asyncio.CancelledError):
            await task
    finally:
        am.BROWSER_IMPORT_INTERVAL_SECONDS = original_interval

    assert browser.calls == 1, "failed import must back off a full interval"
    assert calls["monitor"] > 5
