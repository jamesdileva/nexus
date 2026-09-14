"""FastAPI application entry point for Nexus.

Runs a local-only API server (binds to 127.0.0.1). All data processing
stays on-device per the privacy architecture.
"""

import asyncio
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.api.v1 import api_router
from app.db import connection
from app.services.collector.application_monitor import run_collection_loop
from app.services.scheduling.recommendation_scheduler import RecommendationScheduler


@asynccontextmanager
async def lifespan(_: FastAPI):
    """Initialize local storage and start background collection + scheduling."""
    connection.init_db()
    collector = asyncio.create_task(run_collection_loop())
    # Short-delayed catch-up so a restart days after the observation window
    # generates promptly instead of waiting another full 24h interval.
    scheduler_task = asyncio.create_task(
        RecommendationScheduler().schedule_daily(startup_delay_seconds=5.0)
    )
    yield
    for task in (collector, scheduler_task):
        task.cancel()
        try:
            await task
        except asyncio.CancelledError:
            pass


app = FastAPI(
    title="Nexus API",
    version="0.1.0",
    description="Local API for the Nexus personal intelligence system.",
    lifespan=lifespan,
)

# Frontend dev server, packaged Tauri webview (Windows serves the app from
# http://tauri.localhost; macOS/Linux from tauri://localhost), and the
# packaged file:// renderer (Origin: null). Methods/headers are restricted
# to what the v1 API and its clients use; no wildcard policies.
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "http://127.0.0.1:5173",
        "http://tauri.localhost",
        "tauri://localhost",
        "null",
    ],
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "DELETE", "OPTIONS"],
    allow_headers=["Content-Type"],
)


@app.exception_handler(Exception)
async def unhandled_exception_handler(request: Request, exc: Exception) -> JSONResponse:
    """Return a structured error body instead of a raw traceback."""
    return JSONResponse(
        status_code=500,
        content={"detail": "Internal server error"},
    )


@app.get("/")
def read_root() -> dict:
    """Health check at the API root."""
    return {"status": "ok"}


@app.get("/health")
def health_check() -> dict:
    """Detailed health check endpoint (includes DB path for diagnostics)."""
    try:
        db_path = str(connection.get_database_path())
    except Exception:
        db_path = "unknown"
    return {"status": "healthy", "db_path": db_path}


app.include_router(api_router, prefix="/api/v1")
