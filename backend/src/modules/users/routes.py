"""HTTP layer for the `users` module - routers only (TZ §5.2).

Profile read/update + status. Handlers stay thin. See docs/api/users.md.
"""

from __future__ import annotations

from fastapi import APIRouter

from src.common.schemas import ApiResponse
from src.modules.auth.dependencies import CurrentUserDep  # noqa: TC001 - FastAPI resolves this annotation at runtime
from src.modules.users.schemas import ProfileUpdate, ProfileView, StatusView
from src.modules.users.service import UsersService

router = APIRouter(prefix="/users", tags=["users"])

_service = UsersService()


@router.get("/me", response_model=ApiResponse[ProfileView])
async def get_me(current: CurrentUserDep) -> ApiResponse[ProfileView]:
    """Return the current user's profile (TZ §5.2)."""
    return ApiResponse[ProfileView].success(data=await _service.get_profile(current.user_id))


@router.patch("/me", response_model=ApiResponse[ProfileView])
async def update_me(payload: ProfileUpdate, current: CurrentUserDep) -> ApiResponse[ProfileView]:
    """Update the current user's profile (TZ §5.2)."""
    return ApiResponse[ProfileView].success(
        data=await _service.update_profile(current.user_id, payload)
    )


@router.get("/me/status", response_model=ApiResponse[StatusView])
async def get_my_status(current: CurrentUserDep) -> ApiResponse[StatusView]:
    """Return the current user's account status (TZ §5.2)."""
    return ApiResponse[StatusView].success(data=await _service.get_status(current.user_id))


@router.delete("/me", response_model=ApiResponse[dict])
async def delete_me(current: CurrentUserDep) -> ApiResponse[dict]:
    """Anonymize and soft-delete the current user account (152-FZ art. 14)."""
    await _service.delete_self(current.user_id)
    return ApiResponse[dict].success(data={"deleted": True})
