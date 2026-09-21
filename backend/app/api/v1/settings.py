"""Local settings endpoints: observation permissions and preferences.

Single-user system: settings live on the default user row and never leave
the device (Master Architecture rule 3).
"""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Annotated, Optional

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlmodel import Session

from app.api.v1.onboarding import ensure_default_user
from app.core.ai_config import DEFAULT_MODEL
from app.db.connection import get_session
from app.db.models import User

router = APIRouter(prefix="/settings", tags=["settings"])

PERMISSION_KEYS = ("applications", "browser", "files")
MIN_OBSERVATION_DAYS = 7
MAX_OBSERVATION_DAYS = 30
MAX_MODEL_NAME_LENGTH = 100


def _utcnow() -> datetime:
    return datetime.now(timezone.utc).replace(tzinfo=None)


class SettingsData(BaseModel):
    """Full settings snapshot for the default user."""

    permissions: dict[str, bool]
    observation_days: int
    ai_enabled: bool
    ai_model: str


class SettingsUpdate(BaseModel):
    """Partial update; omitted fields keep their current value."""

    permissions: Optional[dict[str, bool]] = None
    observation_days: Optional[int] = Field(
        default=None,
        ge=MIN_OBSERVATION_DAYS,
        le=MAX_OBSERVATION_DAYS,
    )
    ai_enabled: Optional[bool] = None
    ai_model: Optional[str] = Field(default=None, min_length=1, max_length=100)


def _clamp_observation_days(value: Optional[int]) -> int:
    """Defensive read-side clamp; stored values may predate write-side validation."""
    if value is None:
        return MIN_OBSERVATION_DAYS
    return max(MIN_OBSERVATION_DAYS, min(MAX_OBSERVATION_DAYS, value))


def _user_settings(user: User) -> SettingsData:
    return SettingsData(
        permissions=dict(user.permissions or {}),
        observation_days=_clamp_observation_days(user.observation_days),
        ai_enabled=bool(user.ai_enabled),
        ai_model=user.ai_model or DEFAULT_MODEL,
    )


@router.get("", response_model=SettingsData)
def read_settings(
    session: Annotated[Session, Depends(get_session)],
) -> SettingsData:
    """Return the current permissions and observation settings."""
    user = ensure_default_user(session)
    return _user_settings(user)


@router.put("", response_model=SettingsData)
def update_settings(
    update: SettingsUpdate,
    session: Annotated[Session, Depends(get_session)],
) -> SettingsData:
    """Persist a partial settings update and return the full snapshot."""
    if update.permissions is not None:
        unknown = set(update.permissions) - set(PERMISSION_KEYS)
        if unknown:
            raise HTTPException(
                status_code=422,
                detail=f"Unknown permission keys: {sorted(unknown)}",
            )
    user = ensure_default_user(session)
    if update.permissions is not None:
        user.permissions = dict(update.permissions)
    if update.observation_days is not None:
        user.observation_days = update.observation_days
    if update.ai_enabled is not None:
        user.ai_enabled = update.ai_enabled
    if update.ai_model is not None:
        user.ai_model = update.ai_model.strip() or DEFAULT_MODEL
    user.updated_at = _utcnow()
    session.add(user)
    session.commit()
    session.refresh(user)
    return _user_settings(user)
