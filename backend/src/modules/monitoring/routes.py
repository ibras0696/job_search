"""HTTP layer for the `monitoring` module - routers only, no business logic.

Owner-scoped observability of the autonomous agents (auto-apply clicker, AI
screening/cover-letter, status sync). Handlers stay thin and delegate to the
service (CONVENTIONS §1). See docs/api/monitoring.md.
"""

from __future__ import annotations

import asyncio
import json
import uuid  # noqa: TC003 - FastAPI resolves path-param annotations at runtime

from fastapi import APIRouter, Query, Request
from fastapi.responses import StreamingResponse

from src.common.schemas import ApiResponse
from src.infrastructure.redis_client import get_redis
from src.modules.auth.dependencies import (
    CurrentUserDep,
    get_current_user,
)
from src.modules.monitoring.live import live_channel, recent_live_events
from src.modules.monitoring.schemas import (
    AgentRunListView,
    AgentRunView,
    AiStatsView,
    LiveEventView,
    MonitoringOverview,
)
from src.modules.monitoring.service import MonitoringService

router = APIRouter(prefix="/monitoring", tags=["monitoring"])

_service = MonitoringService()


@router.get("/overview", response_model=ApiResponse[MonitoringOverview])
async def overview(current: CurrentUserDep) -> ApiResponse[MonitoringOverview]:
    """Health tiles for the clicker, AI screening, AI agent and hh session."""
    view = await _service.overview(current.user_id)
    return ApiResponse[MonitoringOverview].success(data=view)


@router.get("/runs", response_model=ApiResponse[AgentRunListView])
async def runs(
    current: CurrentUserDep,
    kind: str | None = None,
    limit: int = Query(default=30, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
) -> ApiResponse[AgentRunListView]:
    """Recorded agent runs, newest first (optionally filtered by kind)."""
    view = await _service.runs(current.user_id, kind=kind, limit=limit, offset=offset)
    return ApiResponse[AgentRunListView].success(data=view)


@router.get("/runs/{run_id}", response_model=ApiResponse[AgentRunView])
async def run_detail(run_id: uuid.UUID, current: CurrentUserDep) -> ApiResponse[AgentRunView]:
    """One recorded run with its full breakdown (drill-down)."""
    view = await _service.run_detail(current.user_id, run_id)
    return ApiResponse[AgentRunView].success(data=view)


@router.get("/ai", response_model=ApiResponse[AiStatsView])
async def ai_stats(current: CurrentUserDep) -> ApiResponse[AiStatsView]:
    """Detailed AI-agent stats: per-task rates/latency, daily volume, errors."""
    view = await _service.ai_stats(current.user_id)
    return ApiResponse[AiStatsView].success(data=view)


@router.get("/live/recent", response_model=ApiResponse[list[LiveEventView]])
async def live_recent(
    current: CurrentUserDep,
    limit: int = Query(default=50, ge=1, le=100),
) -> ApiResponse[list[LiveEventView]]:
    """Recent compact realtime events, retained in Redis for page refreshes."""
    rows = await recent_live_events(current.user_id, limit=limit)
    return ApiResponse[list[LiveEventView]].success(
        data=[LiveEventView(**row) for row in rows]
    )


@router.get("/live/stream")
async def live_stream(request: Request) -> StreamingResponse:
    """SSE stream with compact realtime monitoring events for the current owner."""
    current = get_current_user(request)
    channel = live_channel(current.user_id)

    async def _events():
        pubsub = get_redis().pubsub()
        await pubsub.subscribe(channel)
        try:
            yield "event: ready\ndata: {}\n\n"
            while not await request.is_disconnected():
                message = await pubsub.get_message(
                    ignore_subscribe_messages=True,
                    timeout=10.0,
                )
                if message and message.get("type") == "message":
                    data = message.get("data")
                    if isinstance(data, str):
                        yield f"event: live\ndata: {data}\n\n"
                else:
                    yield f"event: ping\ndata: {json.dumps({})}\n\n"
                await asyncio.sleep(0)
        finally:
            await pubsub.unsubscribe(channel)
            await pubsub.close()

    return StreamingResponse(
        _events(),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
    )
