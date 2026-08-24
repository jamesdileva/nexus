"""ProcessingService: aggregates activity events into summaries and sessions."""

from __future__ import annotations

from datetime import datetime, timedelta
from typing import Optional

from app.db.models import ActivityEvent
from app.repositories.activity import ActivityRepository
from sqlmodel import Session

SESSION_GAP = timedelta(minutes=30)

CATEGORY_MAP: dict[str, str] = {
    "code.exe": "Development",
    "pycharm64.exe": "Development",
    "idea64.exe": "Development",
    "devenv.exe": "Development",
    "git.exe": "Development",
    "cmd.exe": "Development",
    "powershell.exe": "Development",
    "pwsh.exe": "Development",
    "windowsterminal.exe": "Development",
    "chrome.exe": "Browsing",
    "msedge.exe": "Browsing",
    "firefox.exe": "Browsing",
    "brave.exe": "Browsing",
    "slack.exe": "Communication",
    "teams.exe": "Communication",
    "discord.exe": "Communication",
    "outlook.exe": "Communication",
    "winword.exe": "Productivity",
    "excel.exe": "Productivity",
    "powerpnt.exe": "Productivity",
    "onenote.exe": "Productivity",
    "notion.exe": "Productivity",
    "figma.exe": "Design",
    "photoshop.exe": "Design",
    "gimp-2.10.exe": "Design",
    "spotify.exe": "Media",
    "vlc.exe": "Media",
    "explorer.exe": "System",
}


def _normalize_application(application: str) -> str:
    """Lower-cased file name of a process path or name (e.g., 'code.exe')."""
    return application.replace("\\", "/").rsplit("/", 1)[-1].lower()


def categorize(application: str) -> str:
    """Map an application process name to a coarse activity category."""
    return CATEGORY_MAP.get(_normalize_application(application), "Other")


class ProcessingService:
    """Aggregates activity events into today/history/breakdown summaries."""

    def __init__(self, session: Session) -> None:
        self.repository = ActivityRepository(session)

    def get_today_summary(self, user_id: str) -> dict[str, int]:
        """Total tracked duration per application since local midnight."""
        return self.repository.get_today_summary(user_id)

    def get_history(self, user_id: str, days: int) -> dict[str, dict]:
        """Daily totals plus hour-of-day distribution over the last `days` days."""
        return self.repository.get_history(user_id, days)

    def get_app_breakdown(self, user_id: str, days: int) -> list[dict]:
        """Time per application over the last `days` days with category and share."""
        rows = self.repository.get_app_breakdown(user_id, days)
        total_ms = sum(row["total_ms"] for row in rows)
        return [
            {
                "application": row["application"],
                "category": categorize(row["application"]),
                "total_ms": row["total_ms"],
                "percentage": (
                    round(row["total_ms"] / total_ms * 100, 2)
                    if total_ms > 0
                    else 0.0
                ),
            }
            for row in rows
        ]

    @staticmethod
    def detect_sessions(
        events: list[ActivityEvent],
    ) -> list[list[ActivityEvent]]:
        """Group chronologically ordered events into sessions.

        A gap of more than SESSION_GAP (30 minutes) between consecutive
        events starts a new session.
        """
        ordered = sorted(events, key=lambda event: event.timestamp)
        sessions: list[list[ActivityEvent]] = []
        current: list[ActivityEvent] = []
        last_timestamp: Optional[datetime] = None
        for event in ordered:
            if (
                last_timestamp is not None
                and event.timestamp - last_timestamp > SESSION_GAP
            ):
                sessions.append(current)
                current = []
            current.append(event)
            last_timestamp = event.timestamp
        if current:
            sessions.append(current)
        return sessions
