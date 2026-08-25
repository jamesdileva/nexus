"""Desktop sidecar entry point for the packaged Nexus backend.

Packaged into ``dist/nexus-backend.exe`` by ``nexus-backend.spec``
(docs/integration.md section 3.6; PyInstaller is a BUILD-TIME ONLY tool).
Runs the FastAPI app bound to loopback only. The Tauri shell spawns this
executable args-less and health-waits on ``/health``.

When frozen, a durable default database location is used because the
packaged default derived from ``__file__`` would land in the temporary
one-file extraction directory and be lost on exit.
"""

import os
import sys
from pathlib import Path

from app.main import app  # noqa: F401 -- static import keeps the package collected

import uvicorn


def _apply_frozen_db_default() -> None:
    """Point NEXUS_DB_PATH at a durable location when running frozen."""
    if not getattr(sys, "frozen", False):
        return
    if os.environ.get("NEXUS_DB_PATH"):
        return
    base = os.environ.get("LOCALAPPDATA") or str(Path.home())
    os.environ["NEXUS_DB_PATH"] = str(Path(base) / "Nexus" / "nexus.db")


def main() -> None:
    """Run the API server on 127.0.0.1 only."""
    _apply_frozen_db_default()
    port = int(os.environ.get("NEXUS_BACKEND_PORT") or 8000)
    uvicorn.run("app.main:app", host="127.0.0.1", port=port)


if __name__ == "__main__":
    main()
