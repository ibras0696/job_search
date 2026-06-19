"""Repository for the `credentials` module - SQLAlchemy queries only (CONVENTIONS §1)."""

from __future__ import annotations

from typing import TYPE_CHECKING

from sqlalchemy import select

from src.modules.credentials.models import Credential

if TYPE_CHECKING:
    import uuid
    from collections.abc import Sequence

    from sqlalchemy.ext.asyncio import AsyncSession


class CredentialsRepository:
    """All DB access for encrypted credentials."""

    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def list_for_owner(self, owner_id: uuid.UUID) -> Sequence[Credential]:
        result = await self.session.execute(
            select(Credential)
            .where(Credential.owner_id == owner_id, Credential.is_deleted.is_(False))
            .order_by(Credential.created_at.desc())
        )
        return result.scalars().all()

    async def get_owned(self, cred_id: uuid.UUID, owner_id: uuid.UUID) -> Credential | None:
        result = await self.session.execute(
            select(Credential).where(
                Credential.id == cred_id,
                Credential.owner_id == owner_id,
                Credential.is_deleted.is_(False),
            )
        )
        return result.scalar_one_or_none()

    async def add(self, credential: Credential) -> Credential:
        self.session.add(credential)
        await self.session.flush()
        return credential
