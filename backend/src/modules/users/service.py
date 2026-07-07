"""Application service for the `users` module - orchestration (CONVENTIONS §1).

Profile read/update + status. One business op = one commit (UoW).
"""

from __future__ import annotations

from typing import TYPE_CHECKING

from src.common.exceptions import NotFoundError
from src.infrastructure.uow import UnitOfWork
from src.modules.auth.models import UserStatus
from src.modules.users.repository import UsersRepository
from src.modules.users.schemas import ProfileUpdate, ProfileView, StatusView

if TYPE_CHECKING:
    import uuid

    from src.modules.users.models import User


def _view(user: User) -> ProfileView:
    return ProfileView(
        id=str(user.id),
        email=user.email,
        role=user.role,
        status=user.status,
        display_name=user.display_name,
    )


class UsersService:
    """Use-cases: get profile, update profile, get status, self-delete."""

    async def get_profile(self, user_id: uuid.UUID) -> ProfileView:
        async with UnitOfWork() as uow:
            return _view(await self._require(uow, user_id))

    async def update_profile(self, user_id: uuid.UUID, patch: ProfileUpdate) -> ProfileView:
        async with UnitOfWork() as uow:
            user = await self._require(uow, user_id)
            if patch.display_name is not None:
                user.display_name = patch.display_name
            await uow.session.flush()
            return _view(user)

    async def get_status(self, user_id: uuid.UUID) -> StatusView:
        async with UnitOfWork() as uow:
            return StatusView(status=(await self._require(uow, user_id)).status)

    async def delete_self(self, user_id: uuid.UUID) -> None:
        """Anonymize and soft-delete the current user account (152-FZ art. 14).

        Clears all PII fields and blocks the account so sessions are rejected
        immediately on the next token verification. A deleted email address is
        replaced with a non-reversible placeholder so the unique constraint is
        preserved and re-registration with the same address remains possible.
        """
        async with UnitOfWork() as uow:
            user = await UsersRepository(uow.session).get(user_id)
            if user is None:
                raise NotFoundError("User not found.", code="user_not_found")
            user.email = f"deleted_{user_id}@deleted.local"
            user.display_name = None
            user.password_hash = ""
            user.status = UserStatus.BLOCKED
            await uow.session.flush()

    async def _require(self, uow: UnitOfWork, user_id: uuid.UUID) -> User:
        user = await UsersRepository(uow.session).get(user_id)
        if user is None:
            raise NotFoundError("User not found.", code="user_not_found")
        return user
