"""HTTP layer for the `autopilot` module - thin routes only."""

from __future__ import annotations

from fastapi import APIRouter

from src.common.schemas import ApiResponse
from src.modules.auth.dependencies import (
    CurrentUserDep,  # noqa: TC001 - FastAPI resolves this annotation at runtime
)
from src.modules.autopilot.schemas import (
    AutopilotLogEntry,
    AutopilotRunRequest,
    AutopilotRunResult,
    AutopilotSettingsPatch,
    AutopilotSettingsView,
    AutopilotStatusView,
)
from src.modules.autopilot.service import AutopilotService

router = APIRouter(prefix="/autopilot", tags=["autopilot"])

_service = AutopilotService()


@router.get("/settings", response_model=ApiResponse[AutopilotSettingsView])
async def get_settings(current: CurrentUserDep) -> ApiResponse[AutopilotSettingsView]:
    view = await _service.get_settings(current.user_id)
    return ApiResponse[AutopilotSettingsView].success(data=view)


@router.patch("/settings", response_model=ApiResponse[AutopilotSettingsView])
async def update_settings(
    payload: AutopilotSettingsPatch, current: CurrentUserDep
) -> ApiResponse[AutopilotSettingsView]:
    view = await _service.update_settings(current.user_id, payload)
    return ApiResponse[AutopilotSettingsView].success(data=view)


@router.get("/status", response_model=ApiResponse[AutopilotStatusView])
async def get_status(current: CurrentUserDep) -> ApiResponse[AutopilotStatusView]:
    view = await _service.status(current.user_id)
    return ApiResponse[AutopilotStatusView].success(data=view)


@router.get("/log", response_model=ApiResponse[list[AutopilotLogEntry]])
async def get_log(current: CurrentUserDep) -> ApiResponse[list[AutopilotLogEntry]]:
    entries = await _service.log(current.user_id)
    return ApiResponse[list[AutopilotLogEntry]].success(data=entries)


@router.post("/run", response_model=ApiResponse[AutopilotRunResult])
async def run_autopilot(
    payload: AutopilotRunRequest, current: CurrentUserDep
) -> ApiResponse[AutopilotRunResult]:
    result = await _service.run(current.user_id, payload)
    return ApiResponse[AutopilotRunResult].success(data=result)
