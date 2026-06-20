"""Application service for the `superadmin` module - use-case orchestration.

Coordinates the moderation domain rules + repository inside a UnitOfWork
(CONVENTIONS §1). One business op = one commit. No SQL and no pure rules here.

Moderation mutates the existing ``User.status`` (reused from auth, not a new
concept) and journals each action through ``ComplianceService.record_event``
(reused, append-only audit). The audit write is the compliance module's own
self-contained transaction; the status change is this op's single commit.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

from src.common.exceptions import NotFoundError
from src.infrastructure.uow import UnitOfWork
from src.modules.auth.models import UserStatus
from src.modules.compliance.service import ComplianceService
from src.modules.superadmin.domain.moderation import (
    ensure_approvable,
    ensure_blockable,
    ensure_unblockable,
)
from src.modules.superadmin.repository import SuperadminRepository
from src.modules.superadmin.schemas import (
    AdminUserView,
    PlatformOverview,
    UserPage,
)

if TYPE_CHECKING:
    import uuid

    from src.modules.auth.models import User

_DEFAULT_LIMIT = 50
_MAX_LIMIT = 200


def _view(user: User) -> AdminUserView:
    return AdminUserView(
        id=str(user.id),
        email=user.email,
        role=user.role,
        status=user.status,
        display_name=user.display_name,
        last_login_at=user.last_login_at,
        created_at=user.created_at,
    )


class SuperadminService:
    """Use-cases: list users, approve / block / unblock, platform overview."""

    def __init__(self, audit: ComplianceService | None = None) -> None:
        # Injected so the audit seam can be swapped in tests (DIP, CONVENTIONS §0).
        self._audit = audit or ComplianceService()

    async def list_users(
        self,
        *,
        status: UserStatus | None = None,
        limit: int = _DEFAULT_LIMIT,
        offset: int = 0,
    ) -> UserPage:
        """Page over all users with an optional status filter (TZ §11.3)."""
        bounded = max(1, min(limit, _MAX_LIMIT))
        start = max(0, offset)
        async with UnitOfWork() as uow:
            repo = SuperadminRepository(uow.session)
            rows = await repo.list_users(status=status, limit=bounded, offset=start)
            total = await repo.count_users(status=status)
            return UserPage(
                items=[_view(u) for u in rows],
                total=total,
                limit=bounded,
                offset=start,
            )

    async def approve(
        self, actor_id: uuid.UUID, user_id: uuid.UUID
    ) -> AdminUserView:
        """Approve a pending user, activating the account (TZ §11.1)."""
        view = await self._set_status(
            user_id, UserStatus.ACTIVE, guard=ensure_approvable
        )
        await self._journal(actor_id, "user.approved", user_id)
        return view

    async def block(
        self, actor_id: uuid.UUID, user_id: uuid.UUID, reason: str | None = None
    ) -> AdminUserView:
        """Block a user, closing platform access (TZ §11.1, §11.5)."""
        view = await self._set_status(
            user_id, UserStatus.BLOCKED, guard=ensure_blockable
        )
        await self._journal(actor_id, "user.blocked", user_id, {"reason": reason})
        return view

    async def unblock(
        self, actor_id: uuid.UUID, user_id: uuid.UUID
    ) -> AdminUserView:
        """Unblock a user, restoring active access (TZ §11.5)."""
        view = await self._set_status(
            user_id, UserStatus.ACTIVE, guard=ensure_unblockable
        )
        await self._journal(actor_id, "user.unblocked", user_id)
        return view

    async def overview(self) -> PlatformOverview:
        """Platform KPIs via real aggregation across existing tables (TZ §12.4)."""
        async with UnitOfWork() as uow:
            repo = SuperadminRepository(uow.session)
            by_status = await repo.count_users_by_status()
            total_applications = await repo.count_applications()
        return PlatformOverview(
            total_users=sum(by_status.values()),
            pending_users=by_status.get(UserStatus.PENDING.value, 0),
            active_users=by_status.get(UserStatus.ACTIVE.value, 0),
            blocked_users=by_status.get(UserStatus.BLOCKED.value, 0),
            total_applications=total_applications,
        )

    async def _set_status(
        self, user_id: uuid.UUID, target: UserStatus, *, guard
    ) -> AdminUserView:
        """Load, apply the domain guard, mutate status; one commit (UoW)."""
        async with UnitOfWork() as uow:
            user = await SuperadminRepository(uow.session).get_user(user_id)
            if user is None or user.is_deleted:
                raise NotFoundError("User not found.", code="user_not_found")
            guard(user.status, user.role)
            user.status = target
            await uow.session.flush()
            return _view(user)

    async def _journal(
        self,
        actor_id: uuid.UUID,
        action: str,
        user_id: uuid.UUID,
        meta: dict | None = None,
    ) -> None:
        """Append a moderation audit event (reused compliance seam, TZ §11.1)."""
        await self._audit.record_event(
            actor_id,
            action=action,
            entity_type="user",
            entity_id=str(user_id),
            meta=meta or {},
        )
