"""AI usage limits controlled by superadmin."""

from __future__ import annotations

from datetime import UTC, datetime, time
from typing import TYPE_CHECKING

from sqlalchemy import func, select

from src.common.exceptions import PaymentRequiredError
from src.infrastructure.uow import UnitOfWork
from src.modules.ai.models import AiLimitSettings, AiUsageEvent
from src.modules.ai.schemas import AiLimitSettingsPatch, AiLimitSettingsView

if TYPE_CHECKING:
    import uuid


def _view(row: AiLimitSettings) -> AiLimitSettingsView:
    return AiLimitSettingsView(
        enabled=row.enabled,
        daily_calls_per_user=row.daily_calls_per_user,
        daily_input_chars_per_user=row.daily_input_chars_per_user,
        daily_output_chars_per_user=row.daily_output_chars_per_user,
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

    async def ensure_allowed(self, *, user_id: uuid.UUID | None, input_chars: int) -> None:
        if user_id is None:
            return
        async with UnitOfWork() as uow:
            settings = await self._settings(uow.session)
            if not settings.enabled:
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
                        AiUsageEvent.created_at >= start,
                    )
                )
            ).one()
            calls, in_chars, out_chars = (int(row[0]), int(row[1]), int(row[2]))
            if settings.daily_calls_per_user and calls >= settings.daily_calls_per_user:
                raise PaymentRequiredError("Daily AI call limit reached.", code="ai_limit_calls")
            if (
                settings.daily_input_chars_per_user
                and in_chars + input_chars > settings.daily_input_chars_per_user
            ):
                raise PaymentRequiredError("Daily AI input limit reached.", code="ai_limit_input")
            if settings.daily_output_chars_per_user and out_chars >= settings.daily_output_chars_per_user:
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
