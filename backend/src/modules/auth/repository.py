"""Repository for the `auth` module - SQLAlchemy queries only (CONVENTIONS §1)."""

from __future__ import annotations

from datetime import UTC, datetime
from typing import TYPE_CHECKING

from sqlalchemy import select

from src.modules.auth.models import (
    Consent,
    ConsentType,
    ModerationRequest,
    ModerationStatus,
    User,
)

if TYPE_CHECKING:
    import uuid

    from sqlalchemy.ext.asyncio import AsyncSession


class AuthRepository:
    """All DB access for identity, moderation and consent."""

    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def get_user_by_email(self, email: str) -> User | None:
        result = await self.session.execute(select(User).where(User.email == email))
        return result.scalar_one_or_none()

    async def get_user_by_id(self, user_id: uuid.UUID) -> User | None:
        return await self.session.get(User, user_id)

    async def create_registration(self, *, user: User, policy_version: str) -> ModerationRequest:
        """Persist a pending user + its moderation request + consent records.

        Flushed so generated ids are available; the single commit is the UoW's.
        """
        self.session.add(user)
        await self.session.flush()

        request = ModerationRequest(user_id=user.id, status=ModerationStatus.PENDING)
        self.session.add(request)

        now = datetime.now(UTC)
        for consent_type in (ConsentType.PDN_PROCESSING, ConsentType.PRIVACY_POLICY):
            self.session.add(
                Consent(
                    user_id=user.id,
                    type=consent_type,
                    policy_version=policy_version,
                    granted_at=now,
                )
            )
        await self.session.flush()
        return request

    async def touch_last_login(self, user: User) -> None:
        user.last_login_at = datetime.now(UTC)
        await self.session.flush()
