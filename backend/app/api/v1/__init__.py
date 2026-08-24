"""Version 1 API routers, all mounted under /api/v1."""

from fastapi import APIRouter

from app.api.v1 import (
    activity,
    analysis,
    behavior,
    export,
    feedback,
    onboarding,
    recommendations,
    settings,
)

api_router = APIRouter()
api_router.include_router(onboarding.router)
api_router.include_router(settings.router)
api_router.include_router(analysis.router)
api_router.include_router(activity.router)
api_router.include_router(activity.browser_router)
api_router.include_router(behavior.router)
api_router.include_router(recommendations.router)
api_router.include_router(feedback.router)
api_router.include_router(export.router)

__all__ = ["api_router"]
