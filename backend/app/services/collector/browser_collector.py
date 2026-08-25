"""Browser intelligence collector.

Reads local browser profile metadata (history rows, bookmarks) from Chromium
(Chrome/Edge) and Firefox (Mozilla) profile files and stores it through the
activity repository as ``browser_visit`` activity events paired with
``browser_events`` rows.

Privacy: only URLs, domains, page titles, timestamps and bookmark names are
read. Page content is never accessed (Master Architecture §13.3).
"""

from __future__ import annotations

import json
import logging
import os
import shutil
import sqlite3
import tempfile
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Callable, Optional
from urllib.parse import parse_qs, urlparse

from sqlmodel import Session

from app.repositories.activity import ActivityRepository

logger = logging.getLogger(__name__)

CHROME_EPOCH_OFFSET_SECONDS = 11644473600  # 1601-01-01 -> 1970-01-01
CHROMIUM_HISTORY_FILE = "History"
CHROMIUM_BOOKMARKS_FILE = "Bookmarks"
FIREFOX_HISTORY_FILE = "places.sqlite"

_SEARCH_PARAMS = {
    "google": "q",
    "bing": "q",
    "duckduckgo": "q",
    "reddit": "q",
    "stackoverflow": "q",
    "youtube": "search_query",
}

_DATA_DIR = Path(__file__).resolve().parents[2] / "data"
_DOMAIN_CATEGORIES_PATH = _DATA_DIR / "domain_categories.json"


def _utcnow() -> datetime:
    """Current UTC time as a naive datetime (SQLite-friendly)."""
    return datetime.now(timezone.utc).replace(tzinfo=None)


def load_domain_categories(path: Optional[Path] = None) -> dict[str, dict[str, list[str]]]:
    """Load the domain/keyword -> interest-category mapping."""
    with open(path or _DOMAIN_CATEGORIES_PATH, encoding="utf-8") as handle:
        return json.load(handle)


def chrome_time_to_datetime(chrome_timestamp: int) -> datetime:
    """Convert Chromium microseconds-since-1601 to naive UTC datetime."""
    seconds = chrome_timestamp / 1_000_000 - CHROME_EPOCH_OFFSET_SECONDS
    return datetime.fromtimestamp(seconds, tz=timezone.utc).replace(tzinfo=None)


def _naive_to_epoch_seconds(naive_utc: datetime) -> float:
    """Epoch seconds for a naive datetime already expressed in UTC."""
    return naive_utc.replace(tzinfo=timezone.utc).timestamp()


def extract_domain(url: str) -> str:
    """Base hostname of ``url`` (e.g. "https://a.docs.com/x" -> "docs.com")."""
    host = (urlparse(url).hostname or "").lower()
    return host[4:] if host.startswith("www.") else host


def extract_search_query(url: str) -> Optional[str]:
    """Search term carried by a known search-engine URL, or None."""
    parsed = urlparse(url)
    host = extract_domain(url)
    for engine, param in _SEARCH_PARAMS.items():
        if engine in host:
            values = parse_qs(parsed.query).get(param, [])
            return values[0] if values else None
    return None


def default_profile_dirs() -> list[Path]:
    """Existing local browser profile directories (Windows layouts)."""
    candidates: list[Path] = []
    local = os.environ.get("LOCALAPPDATA")
    roaming = os.environ.get("APPDATA")
    if local:
        candidates.extend(
            [
                Path(local) / "Google" / "Chrome" / "User Data" / "Default",
                Path(local) / "Microsoft" / "Edge" / "User Data" / "Default",
            ]
        )
    if roaming:
        profiles_root = Path(roaming) / "Mozilla" / "Firefox" / "Profiles"
        if profiles_root.is_dir():
            candidates.extend(sorted(profiles_root.iterdir()))
    return [path for path in candidates if path.is_dir()]


def _browser_label(profile_dir: Path) -> str:
    """Executable-style label for the browser owning ``profile_dir``."""
    lowered = str(profile_dir).lower()
    if "chrome" in lowered:
        return "chrome.exe"
    if "edge" in lowered:
        return "msedge.exe"
    if "firefox" in lowered or "mozilla" in lowered:
        return "firefox.exe"
    return "browser.exe"


def _copy_open(db_path: Path) -> sqlite3.Connection:
    """Open a temp copy of ``db_path`` including its uncheckpointed WAL.

    Firefox and Chromium keep recent commits in a ``-wal`` sidecar while
    running; copying only the main file would silently drop the newest
    visits, so the sidecar is copied beside the snapshot before opening.
    """
    handle, temp_name = tempfile.mkstemp(suffix=".sqlite")
    os.close(handle)
    shutil.copy2(db_path, temp_name)
    wal_path = db_path.with_name(db_path.name + "-wal")
    if wal_path.exists():
        shutil.copy2(wal_path, temp_name + "-wal")
    return sqlite3.connect(temp_name)


def _open_readonly(db_path: Path) -> sqlite3.Connection:
    """Open a profile SQLite file read-only, copying it if it is locked."""
    try:
        connection = sqlite3.connect(
            f"file:{db_path.as_posix()}?mode=ro", uri=True, timeout=1.0
        )
        connection.execute("SELECT 1")
        return connection
    except sqlite3.Error:
        logger.debug("Copying locked profile database %s", db_path)
        return _copy_open(db_path)


class BrowserCollector:
    """Stores browser metadata (visits, bookmarks) for one user.

    Profile directories may be injected (tests, portable installs); when
    omitted the standard Windows profile locations are discovered. Each
    method takes the database session so one instance can serve repeated
    collections across short-lived sessions.
    """

    def __init__(
        self,
        user_id: str,
        *,
        profile_dirs: Optional[list[Path]] = None,
        now_fn: Callable[[], datetime] = _utcnow,
        categories: Optional[dict[str, dict[str, list[str]]]] = None,
    ) -> None:
        self.user_id = user_id
        self.profile_dirs = (
            [Path(p) for p in profile_dirs] if profile_dirs else default_profile_dirs()
        )
        self._now = now_fn
        self._categories = categories if categories is not None else load_domain_categories()

    def categorize_domain(self, url: str) -> Optional[str]:
        """Interest category for ``url``'s domain, or None when unknown."""
        domain = extract_domain(url)
        table = self._categories.get("domains", {})
        if domain in table:
            return table[domain]
        for known, category in table.items():
            if domain.endswith(f".{known}"):
                return category
        return None

    def categorize_queries(self, queries: list[str]) -> dict[str, int]:
        """Count search terms per interest category via keyword match.

        Each query contributes to at most one category (first keyword hit);
        queries matching no keyword land under ``uncategorized``.
        """
        counts: dict[str, int] = {}
        uncategorized = 0
        for query in queries:
            text = query.lower()
            hit: Optional[str] = None
            for category, keywords in self._categories.get("keywords", {}).items():
                if any(keyword in text for keyword in keywords):
                    hit = category
                    break
            if hit is None:
                uncategorized += 1
            else:
                counts[hit] = counts.get(hit, 0) + 1
        if uncategorized:
            counts["uncategorized"] = uncategorized
        return dict(sorted(counts.items(), key=lambda item: (-item[1], item[0])))

    def extract_search_query(self, url: str) -> Optional[str]:
        """Search term carried by a known search-engine URL, or None."""
        return extract_search_query(url)

    def collect(self, db_session: Session, days: int = 7) -> dict[str, int]:
        """Run a full collection pass; returns per-source storage counts."""
        history_count = self.collect_history(db_session, days)
        bookmark_count = self.collect_bookmarks(db_session)
        return {"history": history_count, "bookmarks": bookmark_count}

    def collect_history(self, db_session: Session, days: int = 7) -> int:
        """Store history visits newer than ``days``; returns rows added."""
        repository = ActivityRepository(db_session)
        cutoff = self._now() - timedelta(days=days)
        known_keys = repository.get_recent_visit_keys(self.user_id, cutoff)
        added = 0
        for profile_dir in self.profile_dirs:
            label = _browser_label(profile_dir)
            for visit in self._read_profile_history(profile_dir, cutoff):
                key = (visit["url"], visit["timestamp"].isoformat())
                if key in known_keys:
                    continue
                known_keys.add(key)
                repository.create_browser_visit(
                    self.user_id,
                    application=label,
                    url=visit["url"],
                    title=visit["title"],
                    domain=extract_domain(visit["url"]),
                    timestamp=visit["timestamp"],
                    search_query=extract_search_query(visit["url"]),
                )
                added += 1
        return added

    def collect_bookmarks(self, db_session: Session) -> int:
        """Store bookmark entries missing from history; returns rows added."""
        repository = ActivityRepository(db_session)
        known_urls = repository.get_recorded_urls(self.user_id)
        added = 0
        for profile_dir in self.profile_dirs:
            label = _browser_label(profile_dir)
            for bookmark in self._read_profile_bookmarks(profile_dir):
                if bookmark["url"] in known_urls:
                    continue
                known_urls.add(bookmark["url"])
                repository.create_browser_visit(
                    self.user_id,
                    application=label,
                    url=bookmark["url"],
                    title=bookmark["title"],
                    domain=extract_domain(bookmark["url"]),
                    timestamp=self._now(),
                    is_bookmark=True,
                )
                added += 1
        return added

    def collect_search_queries(self, db_session: Session, days: int = 7) -> list[str]:
        """Stored search terms observed within the last ``days`` days."""
        return ActivityRepository(db_session).get_search_queries(self.user_id, days)

    def _read_profile_history(
        self, profile_dir: Path, cutoff: datetime
    ) -> list[dict]:
        """Visit metadata from one profile (Chromium or Firefox layout)."""
        chromium_path = profile_dir / CHROMIUM_HISTORY_FILE
        if chromium_path.exists():
            return self._read_chromium_history(chromium_path, cutoff)
        firefox_path = profile_dir / FIREFOX_HISTORY_FILE
        if firefox_path.exists():
            return self._read_firefox_history(firefox_path, cutoff)
        return []

    def _read_chromium_history(
        self, db_path: Path, cutoff: datetime
    ) -> list[dict]:
        """Visits from a Chromium ``History`` SQLite file.

        Prefers one row per actual visit (``visits`` table); falls back to
        the per-URL ``urls`` view when that table is unavailable.
        """
        cutoff_chrome_us = int(
            (_naive_to_epoch_seconds(cutoff) + CHROME_EPOCH_OFFSET_SECONDS)
            * 1_000_000
        )
        visits: list[dict] = []
        connection = _open_readonly(db_path)
        try:
            try:
                rows = connection.execute(
                    "SELECT u.url, u.title, v.visit_time FROM visits v "
                    "JOIN urls u ON u.id = v.url WHERE v.visit_time >= ? "
                    "ORDER BY v.visit_time",
                    (cutoff_chrome_us,),
                ).fetchall()
            except sqlite3.Error:
                rows = connection.execute(
                    "SELECT url, title, last_visit_time FROM urls "
                    "WHERE last_visit_time >= ? ORDER BY last_visit_time",
                    (cutoff_chrome_us,),
                ).fetchall()
        finally:
            connection.close()
        for url, title, last_visit_time in rows:
            if not url:
                continue
            visits.append(
                {
                    "url": url,
                    "title": title,
                    "timestamp": chrome_time_to_datetime(last_visit_time),
                }
            )
        return visits

    def _read_firefox_history(
        self, db_path: Path, cutoff: datetime
    ) -> list[dict]:
        """Visits from a Firefox ``places.sqlite`` file.

        Prefers one row per actual visit (``moz_historyvisits``); falls
        back to the per-URL ``moz_places`` view when that table is
        unavailable.
        """
        cutoff_unix_us = int(_naive_to_epoch_seconds(cutoff) * 1_000_000)
        visits: list[dict] = []
        connection = _open_readonly(db_path)
        try:
            try:
                rows = connection.execute(
                    "SELECT p.url, p.title, hv.visit_date FROM "
                    "moz_historyvisits hv JOIN moz_places p ON p.id = "
                    "hv.place_id WHERE hv.visit_date >= ? "
                    "ORDER BY hv.visit_date",
                    (cutoff_unix_us,),
                ).fetchall()
            except sqlite3.Error:
                rows = connection.execute(
                    "SELECT url, title, last_visit_date FROM moz_places "
                    "WHERE last_visit_date >= ? ORDER BY last_visit_date",
                    (cutoff_unix_us,),
                ).fetchall()
        except sqlite3.Error as exc:
            logger.debug("Failed reading %s: %s", db_path, exc)
            return []
        finally:
            connection.close()
        for url, title, last_visit_date in rows:
            if not url or last_visit_date is None:
                continue
            visits.append(
                {
                    "url": url,
                    "title": title,
                    "timestamp": datetime.fromtimestamp(
                        last_visit_date / 1_000_000, tz=timezone.utc
                    ).replace(tzinfo=None),
                }
            )
        return visits

    def _read_profile_bookmarks(self, profile_dir: Path) -> list[dict]:
        """Bookmark {title, url} pairs from one profile."""
        chromium_path = profile_dir / CHROMIUM_BOOKMARKS_FILE
        if chromium_path.exists():
            return self._read_chromium_bookmarks(chromium_path)
        firefox_path = profile_dir / FIREFOX_HISTORY_FILE
        if firefox_path.exists():
            return self._read_firefox_bookmarks(firefox_path)
        return []

    def _read_chromium_bookmarks(self, path: Path) -> list[dict]:
        """Bookmark entries from a Chromium ``Bookmarks`` JSON file."""
        try:
            with open(path, encoding="utf-8") as handle:
                document = json.load(handle)
        except (OSError, json.JSONDecodeError) as exc:
            logger.debug("Failed reading %s: %s", path, exc)
            return []
        bookmarks: list[dict] = []

        def walk(node: dict) -> None:
            if node.get("type") == "url":
                url = node.get("url", "")
                if url:
                    bookmarks.append({"title": node.get("name"), "url": url})
            for child in node.get("children", []) or []:
                walk(child)

        roots = document.get("roots", {})
        for root in roots.values():
            if isinstance(root, dict):
                walk(root)
        return bookmarks

    def _read_firefox_bookmarks(self, db_path: Path) -> list[dict]:
        """Bookmark entries from Firefox ``places.sqlite`` tables."""
        bookmarks: list[dict] = []
        connection = _open_readonly(db_path)
        try:
            rows = connection.execute(
                "SELECT b.title, p.url FROM moz_bookmarks b "
                "JOIN moz_places p ON p.id = b.fk WHERE b.type = 1"
            ).fetchall()
        except sqlite3.Error as exc:
            logger.debug("Failed reading %s: %s", db_path, exc)
            return []
        finally:
            connection.close()
        for title, url in rows:
            if url:
                bookmarks.append({"title": title, "url": url})
        return bookmarks
