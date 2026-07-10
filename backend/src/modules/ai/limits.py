"""AI usage limits controlled by superadmin."""

from __future__ import annotations

from datetime import UTC, datetime, time
from typing import TYPE_CHECKING

from sqlalchemy import func, select

from src.common.exceptions import PaymentRequiredError
from src.infrastructure.uow import UnitOfWork
from src.modules.ai.models import AiLimitSettings, AiUsageEvent, UserAiLimitSettings
from src.modules.ai.schemas import (
    AiLimitSettingsPatch,
    AiLimitSettingsView,
    UserAiLimitSettingsPatch,
    UserAiLimitSettingsView,
)
from src.modules.credentials.models import CredentialKind
from src.modules.credentials.repository import CredentialsRepository

if TYPE_CHECKING:
    import uuid


def _view(row: AiLimitSettings) -> AiLimitSettingsView:
    return AiLimitSettingsView(
        enabled=row.enabled,
        daily_calls_per_user=row.daily_calls_per_user,
        daily_input_chars_per_user=row.daily_input_chars_per_user,
        daily_output_chars_per_user=row.daily_output_chars_per_user,
    )


def _user_view(row: UserAiLimitSettings, *, has_user_llm_key: bool) -> UserAiLimitSettingsView:
    return UserAiLimitSettingsView(
        enabled=row.enabled,
        daily_calls=row.daily_calls,
        daily_input_chars=row.daily_input_chars,
        daily_output_chars=row.daily_output_chars,
        has_user_llm_key=has_user_llm_key,
    )


class AiLimitService:
    """Read/update and enforce global AI limits."""

    async def get(self) -> AiLimitSettingsView:
        async with UnitOfWork() as uow:
            return _view(await self._settings(uow.session))

    async def update(self, patch: AiLimitSettingsPatch) -> AiLimitSettingsView:
        async with UnitOfWork() as uow:
            row = await self._settings(uow.session)
            for field, value in patch.model_dump(exclude_unset=True).items():
                if value is not None:
                    setattr(row, field, value)
            await uow.session.flush()
            return _view(row)

    async def get_user(self, owner_id: uuid.UUID) -> UserAiLimitSettingsView:
        async with UnitOfWork() as uow:
            row = await self._user_settings(uow.session, owner_id)
            return _user_view(
                row,
                has_user_llm_key=await self._has_user_llm_key(uow.session, owner_id),
            )

    async def update_user(
        self, owner_id: uuid.UUID, patch: UserAiLimitSettingsPatch
    ) -> UserAiLimitSettingsView:
        async with UnitOfWork() as uow:
            row = await self._user_settings(uow.session, owner_id)
            for field, value in patch.model_dump(exclude_unset=True).items():
                if value is not None:
                    setattr(row, field, value)
            await uow.session.flush()
            return _user_view(
                row,
                has_user_llm_key=await self._has_user_llm_key(uow.session, owner_id),
            )

    async def ensure_allowed(
        self, *, user_id: uuid.UUID | None, input_chars: int, used_platform_key: bool
    ) -> None:
        if user_id is None:
            return
        async with UnitOfWork() as uow:
            if used_platform_key:
                settings = await self._settings(uow.session)
                enabled = settings.enabled
                daily_calls = settings.daily_calls_per_user
                daily_input_chars = settings.daily_input_chars_per_user
                daily_output_chars = settings.daily_output_chars_per_user
            else:
                settings = await self._user_settings(uow.session, user_id)
                enabled = settings.enabled
                daily_calls = settings.daily_calls
                daily_input_chars = settings.daily_input_chars
                daily_output_chars = settings.daily_output_chars
            if not enabled:
                return
            start = datetime.combine(datetime.now(UTC).date(), time.min, tzinfo=UTC)
            row = (
                await uow.session.execute(
                    select(
                        func.count(),
                        func.coalesce(func.sum(AiUsageEvent.input_chars), 0),
                        func.coalesce(func.sum(AiUsageEvent.output_chars), 0),
                    ).where(
                        AiUsageEvent.user_id == user_id,
                        AiUsageEvent.is_deleted.is_(False),
                        AiUsageEvent.used_platform_key.is_(used_platform_key),
                        AiUsageEvent.created_at >= start,
                    )
                )
            ).one()
            calls, in_chars, out_chars = (int(row[0]), int(row[1]), int(row[2]))
            if daily_calls and calls >= daily_calls:
                raise PaymentRequiredError("Daily AI call limit reached.", code="ai_limit_calls")
            if daily_input_chars and in_chars + input_chars > daily_input_chars:
                raise PaymentRequiredError("Daily AI input limit reached.", code="ai_limit_input")
            if daily_output_chars and out_chars >= daily_output_chars:
                raise PaymentRequiredError("Daily AI output limit reached.", code="ai_limit_output")

    @staticmethod
    async def _settings(session) -> AiLimitSettings:
        row = (
            await session.execute(
                select(AiLimitSettings)
                .where(AiLimitSettings.is_deleted.is_(False))
                .order_by(AiLimitSettings.created_at.asc())
                .limit(1)
            )
        ).scalar_one_or_none()
        if row is not None:
            return row
        row = AiLimitSettings(
            enabled=True,
            daily_calls_per_user=100,
            daily_input_chars_per_user=200000,
            daily_output_chars_per_user=200000,
        )
        session.add(row)
        await session.flush()
        return row

    @staticmethod
    async def _user_settings(session, owner_id: uuid.UUID) -> UserAiLimitSettings:
        row = (
            await session.execute(
                select(UserAiLimitSettings).where(
                    UserAiLimitSettings.owner_id == owner_id,
                    UserAiLimitSettings.is_deleted.is_(False),
                )
            )
        ).scalar_one_or_none()
        if row is not None:
            return row
        row = UserAiLimitSettings(
            owner_id=owner_id,
            enabled=False,
            daily_calls=0,
            daily_input_chars=0,
            daily_output_chars=0,
        )
        session.add(row)
        await session.flush()
        return row

    @staticmethod
    async def _has_user_llm_key(session, owner_id: uuid.UUID) -> bool:
        rows = await CredentialsRepository(session).list_for_owner(owner_id)
        return any(row.kind is CredentialKind.LLM for row in rows)
