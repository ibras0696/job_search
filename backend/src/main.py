"""FastAPI application factory (TZ §10, §19).

Middleware order (outer → inner):
    CorrelationId → RequestSizeLimit → TrustedHosts(prod) → CORS
    → SecurityHeaders(prod) → RateLimit(prod)

Security headers and rate limiting are SKIPPED in dev — BaseHTTPMiddleware can
corrupt POST bodies, and the prod-only middleware here is pure ASGI but still
only mounted in prod to mirror the deployment profile.
"""

from __future__ import annotations

import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import Response
from starlette.middleware.trustedhost import TrustedHostMiddleware

from src.common.exceptions import register_exception_handlers
from src.common.metrics import render_metrics
from src.common.schemas import ApiResponse
from src.config import settings
from src.middleware.correlation import CorrelationIdMiddleware
from src.middleware.rate_limit import RateLimitMiddleware
from src.middleware.request_size import RequestSizeLimitMiddleware
from src.middleware.security_headers import SecurityHeadersMiddleware
from src.router import api_router

logger = logging.getLogger(__name__)


def _run_migrations() -> None:
    """Применяет все отставшие Alembic-миграции (idempotent).

    Запускается в отдельном потоке через run_in_executor, чтобы asyncio.run()
    внутри env.py мог создать свой event loop без конфликта с основным.
    """
    from alembic import command  # noqa: PLC0415
    from alembic.config import Config  # noqa: PLC0415

    cfg = Config("alembic.ini")
    command.upgrade(cfg, "head")


@asynccontextmanager
async def _lifespan(app: FastAPI):  # noqa: ARG001
    import asyncio  # noqa: PLC0415
    from concurrent.futures import ThreadPoolExecutor  # noqa: PLC0415

    try:
        loop = asyncio.get_event_loop()
        with ThreadPoolExecutor(max_workers=1) as pool:
            await loop.run_in_executor(pool, _run_migrations)
        logger.info("Alembic migrations: up to date.")
    except Exception:
        logger.exception("Alembic migration failed on startup — continuing anyway.")
    yield


def create_app() -> FastAPI:
    """Build and configure the FastAPI application."""
    app = FastAPI(
        title="JobPilot API",
        version="0.1.0",
        docs_url="/api/docs",
        openapi_url="/api/openapi.json",
        lifespan=_lifespan,
    )

    _add_middleware(app)
    register_exception_handlers(app)
    app.include_router(api_router)
    _add_ops_endpoints(app)
    return app


def _add_middleware(app: FastAPI) -> None:
    """Apply middleware. Starlette runs them in reverse add order, so the LAST
    added is the OUTERMOST. We add inner→outer to realise the TZ §10 order."""
    # Inner (prod-only): RateLimit → SecurityHeaders.
    if settings.is_prod:
        app.add_middleware(RateLimitMiddleware)
        app.add_middleware(SecurityHeadersMiddleware)

    # CORS.
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins_list,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    # TrustedHosts (prod-only).
    if settings.is_prod:
        app.add_middleware(TrustedHostMiddleware, allowed_hosts=settings.allowed_hosts_list)

    # Outer: RequestSizeLimit → CorrelationId (outermost).
    app.add_middleware(RequestSizeLimitMiddleware)
    app.add_middleware(CorrelationIdMiddleware)


def _add_ops_endpoints(app: FastAPI) -> None:
    @app.get("/api/health", response_model=ApiResponse[dict], tags=["ops"])
    async def health() -> ApiResponse[dict]:
        return ApiResponse[dict].success(data={"status": "ok", "env": settings.env})

    @app.get("/api/metrics", tags=["ops"])
    async def metrics() -> Response:
        payload, content_type = render_metrics()
        return Response(content=payload, media_type=content_type)


app = create_app()
