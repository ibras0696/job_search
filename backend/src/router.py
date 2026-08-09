"""Root API router — registers every module router under ``/api/v1`` (TZ §5).

Each domain module owns its own ``routes.py``; this file only aggregates them so
parallel teams never collide on a single handler file.
"""

from __future__ import annotations

from fastapi import APIRouter

from src.modules.ai.routes import router as ai_router
from src.modules.analytics.routes import router as analytics_router
from src.modules.applications.routes import router as applications_router
from src.modules.auth.routes import router as auth_router
from src.modules.autopilot.routes import router as autopilot_router
from src.modules.chat.routes import router as chat_router
from src.modules.compliance.routes import router as compliance_router
from src.modules.credentials.routes import router as credentials_router
from src.modules.hh_web.routes import router as hh_web_router
from src.modules.interview.routes import router as interview_router
from src.modules.monitoring.routes import router as monitoring_router
from src.modules.notifications.routes import router as notifications_router
from src.modules.resumes.routes import router as resumes_router
from src.modules.search.routes import router as search_router
from src.modules.sources.routes import router as sources_router
from src.modules.superadmin.routes import router as superadmin_router
from src.modules.users.routes import router as users_router
from src.modules.web_sessions.routes import router as web_sessions_router

api_router = APIRouter(prefix="/api/v1")

for _r in (
    auth_router,
    users_router,
    credentials_router,
    ai_router,
    resumes_router,
    sources_router,
    search_router,
    applications_router,
    autopilot_router,
    notifications_router,
    analytics_router,
    superadmin_router,
    compliance_router,
    chat_router,
    interview_router,
    hh_web_router,
    web_sessions_router,
    monitoring_router,
):
    api_router.include_router(_r)
