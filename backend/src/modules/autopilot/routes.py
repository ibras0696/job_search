"""HTTP layer for the `autopilot` module - thin routes only."""

from __future__ import annotations

import uuid  # noqa: TC003 - used at runtime by FastAPI path param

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
    AutopilotTaskCreate,
    AutopilotTaskPatch,
    AutopilotTaskView,
)
from src.modules.autopilot.service import AutopilotService

router = APIRouter(prefix="/autopilot", tags=["autopilot"])

_service = AutopilotService()


@router.get("/tasks", response_model=ApiResponse[list[AutopilotTaskView]])
async def list_tasks(current: CurrentUserDep) -> ApiResponse[list[AutopilotTaskView]]:
    """The owner's auto-apply campaigns (target N applications, resume per platform)."""
    return ApiResponse[list[AutopilotTaskView]].success(
        data=await _service.list_tasks(current.user_id)
    )


@router.post("/tasks", response_model=ApiResponse[AutopilotTaskView])
async def create_task(
    payload: AutopilotTaskCreate, current: CurrentUserDep
) -> ApiResponse[AutopilotTaskView]:
    view = await _service.create_task(current.user_id, payload)
    return ApiResponse[AutopilotTaskView].success(data=view)


@router.patch("/tasks/{task_id}", response_model=ApiResponse[AutopilotTaskView])
async def patch_task(
    task_id: uuid.UUID, payload: AutopilotTaskPatch, current: CurrentUserDep
) -> ApiResponse[AutopilotTaskView]:
    view = await _service.patch_task(current.user_id, task_id, payload)
    return ApiResponse[AutopilotTaskView].success(data=view)


@router.delete("/tasks/{task_id}", response_model=ApiResponse[dict])
async def delete_task(task_id: uuid.UUID, current: CurrentUserDep) -> ApiResponse[dict]:
    await _service.delete_task(current.user_id, task_id)
    return ApiResponse[dict].success(data={"deleted": True})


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
