"""AI usage analytics for the superadmin (read-only aggregations over events).

Answers the three analytics questions: platform totals, per-user consumption,
and a recent input/output feed by request kind. No writes here.
"""

from __future__ import annotations

from sqlalchemy import case, func, select

from src.infrastructure.uow import UnitOfWork
from src.modules.ai.models import AiUsageEvent
from src.modules.ai.schemas import AiUsageEventView, AiUsageOverview, AiUserUsage
from src.modules.auth.models import User

_OK = case((AiUsageEvent.ok.is_(True), 1), else_=0)
_PLATFORM = case((AiUsageEvent.used_platform_key.is_(True), 1), else_=0)


def _sum(column) -> object:
    return func.coalesce(func.sum(column), 0)


class AiAnalyticsService:
    """Read-only AI usage aggregations for the superadmin dashboard."""

    async def overview(self) -> AiUsageOverview:
        async with UnitOfWork() as uow:
            row = (
                await uow.session.execute(
                    select(
                        func.count(),
                        _sum(_OK),
                        _sum(AiUsageEvent.input_chars),
                        _sum(AiUsageEvent.output_chars),
                        _sum(AiUsageEvent.tokens_in),
                        _sum(AiUsageEvent.tokens_out),
                        _sum(_PLATFORM),
                    ).where(AiUsageEvent.is_deleted.is_(False))
                )
            ).one()
            by_task = await self._group_count(uow, AiUsageEvent.task)
            by_provider = await self._group_count(uow, AiUsageEvent.provider)
            total, ok, in_chars, out_chars, t_in, t_out, platform = row
            return AiUsageOverview(
                total_calls=int(total),
                ok_calls=int(ok),
                failed_calls=int(total) - int(ok),
                input_chars=int(in_chars),
                output_chars=int(out_chars),
                tokens_in=int(t_in),
                tokens_out=int(t_out),
                platform_key_calls=int(platform),
                by_task=by_task,
                by_provider=by_provider,
            )

    async def by_user(self, *, limit: int = 100) -> list[AiUserUsage]:
        async with UnitOfWork() as uow:
            result = await uow.session.execute(
                select(
                    AiUsageEvent.user_id,
                    User.email,
                    func.count(),
                    _sum(AiUsageEvent.input_chars),
                    _sum(AiUsageEvent.output_chars),
                    _sum(AiUsageEvent.tokens_in),
                    _sum(AiUsageEvent.tokens_out),
                    func.max(AiUsageEvent.created_at),
                )
                .outerjoin(User, User.id == AiUsageEvent.user_id)
                .where(AiUsageEvent.is_deleted.is_(False))
                .group_by(AiUsageEvent.user_id, User.email)
                .order_by(func.count().desc())
                .limit(limit)
            )
            return [
                AiUserUsage(
                    user_id=str(uid) if uid else None,
                    email=email,
                    calls=int(calls),
                    input_chars=int(in_chars),
                    output_chars=int(out_chars),
                    tokens_in=int(t_in),
                    tokens_out=int(t_out),
                    last_used_at=last_used,
                )
                for uid, email, calls, in_chars, out_chars, t_in, t_out, last_used in result.all()
            ]

    async def recent_events(self, *, limit: int = 50) -> list[AiUsageEventView]:
        async with UnitOfWork() as uow:
            result = await uow.session.execute(
                select(AiUsageEvent, User.email)
                .outerjoin(User, User.id == AiUsageEvent.user_id)
                .where(AiUsageEvent.is_deleted.is_(False))
                .order_by(AiUsageEvent.created_at.desc())
                .limit(limit)
            )
            return [
                AiUsageEventView(
                    id=str(e.id),
                    user_id=str(e.user_id) if e.user_id else None,
                    email=email,
                    task=e.task,
                    provider=e.provider,
                    model=e.model,
                    input_chars=e.input_chars,
                    output_chars=e.output_chars,
                    tokens_in=e.tokens_in,
                    tokens_out=e.tokens_out,
                    latency_ms=e.latency_ms,
                    ok=e.ok,
                    error_code=e.error_code,
                    used_platform_key=e.used_platform_key,
                    created_at=e.created_at,
                )
                for e, email in result.all()
            ]

    @staticmethod
    async def _group_count(uow: UnitOfWork, column) -> dict[str, int]:
        result = await uow.session.execute(
            select(column, func.count())
            .where(AiUsageEvent.is_deleted.is_(False))
            .group_by(column)
        )
        return {key: int(count) for key, count in result.all()}
