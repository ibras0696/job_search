"""Repository for the `credentials` module - SQLAlchemy queries only (CONVENTIONS §1)."""

from __future__ import annotations

from typing import TYPE_CHECKING

from sqlalchemy import select, update

from src.modules.credentials.models import Credential, CredentialKind, PlatformAiProvider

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

    async def list_owner_ids_with_source(self, source: str) -> Sequence[uuid.UUID]:
        """Distinct owner ids that have a SOURCE credential for ``source``.

        The scheduled status-sync task's work list: every owner who connected a
        given platform session (e.g. ``hh_web``), regardless of autopilot state.
        """
        result = await self.session.execute(
            select(Credential.owner_id)
            .where(
                Credential.kind == CredentialKind.SOURCE,
                Credential.provider == source,
                Credential.is_deleted.is_(False),
            )
            .distinct()
        )
        return list(result.scalars().all())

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

    async def clear_owner_llm_defaults(
        self, owner_id: uuid.UUID, *, except_id: uuid.UUID | None = None
    ) -> None:
        """Unset the user's default LLM credential, optionally keeping one."""
        stmt = update(Credential).where(
            Credential.owner_id == owner_id,
            Credential.kind == CredentialKind.LLM,
            Credential.is_default.is_(True),
            Credential.is_deleted.is_(False),
        )
        if except_id is not None:
            stmt = stmt.where(Credential.id != except_id)
        await self.session.execute(stmt.values(is_default=False))


class PlatformAiRepository:
    """DB access for platform-wide AI provider keys (superadmin-managed)."""

    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def list_all(self) -> Sequence[PlatformAiProvider]:
        result = await self.session.execute(
            select(PlatformAiProvider)
            .where(PlatformAiProvider.is_deleted.is_(False))
            .order_by(PlatformAiProvider.created_at.desc())
        )
        return result.scalars().all()

    async def get(self, provider_id: uuid.UUID) -> PlatformAiProvider | None:
        result = await self.session.execute(
            select(PlatformAiProvider).where(
                PlatformAiProvider.id == provider_id,
                PlatformAiProvider.is_deleted.is_(False),
            )
        )
        return result.scalar_one_or_none()

    async def get_default(self) -> PlatformAiProvider | None:
        """The enabled default provider used as the platform AI fallback."""
        result = await self.session.execute(
            select(PlatformAiProvider).where(
                PlatformAiProvider.is_deleted.is_(False),
                PlatformAiProvider.enabled.is_(True),
                PlatformAiProvider.is_default.is_(True),
            )
        )
        return result.scalars().first()

    async def clear_defaults(self, *, except_id: uuid.UUID | None = None) -> None:
        """Unset is_default on all rows (optionally keeping one) - single default."""
        stmt = update(PlatformAiProvider).where(PlatformAiProvider.is_default.is_(True))
        if except_id is not None:
            stmt = stmt.where(PlatformAiProvider.id != except_id)
        await self.session.execute(stmt.values(is_default=False))

    async def add(self, provider: PlatformAiProvider) -> PlatformAiProvider:
        self.session.add(provider)
        await self.session.flush()
        return provider
