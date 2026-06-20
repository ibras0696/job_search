"""Pure moderation business rules - no I/O (CONVENTIONS §1, TZ §11.1, §11.5).

Answers *"is this moderation action allowed against this user?"*. Pure functions,
unit-testable without a DB or network. The service loads the user, calls these
rules, then persists. Reuses the existing ``UserStatus`` / ``UserRole`` enums
from the auth module (DRY); it does not define a new status concept.

State machine for ``User.status``:
    pending  -> active  (approve)
    active   -> blocked (block)
    pending  -> blocked (block)
    blocked  -> active  (unblock)
"""

from __future__ import annotations

from src.common.exceptions import ConflictError, ForbiddenError
from src.modules.auth.models import UserRole, UserStatus


def ensure_approvable(status: UserStatus, role: UserRole) -> None:
    """Allow approving only a pending, non-admin account (TZ §11.1).

    Raises ``ForbiddenError`` for an admin target and ``ConflictError`` when the
    account is not pending (already active or blocked).
    """
    _ensure_not_admin(role)
    if status != UserStatus.PENDING:
        raise ConflictError(
            "Only a pending user can be approved.", code="not_pending"
        )


def ensure_blockable(status: UserStatus, role: UserRole) -> None:
    """Allow blocking any non-admin account that is not already blocked.

    Raises ``ForbiddenError`` for an admin target and ``ConflictError`` when the
    account is already blocked.
    """
    _ensure_not_admin(role)
    if status == UserStatus.BLOCKED:
        raise ConflictError("User is already blocked.", code="already_blocked")


def ensure_unblockable(status: UserStatus, role: UserRole) -> None:
    """Allow unblocking only a currently blocked, non-admin account.

    Raises ``ForbiddenError`` for an admin target and ``ConflictError`` when the
    account is not blocked.
    """
    _ensure_not_admin(role)
    if status != UserStatus.BLOCKED:
        raise ConflictError("User is not blocked.", code="not_blocked")


def _ensure_not_admin(role: UserRole) -> None:
    """A superadmin account is never a moderation target (TZ §11)."""
    if role == UserRole.SUPERADMIN:
        raise ForbiddenError(
            "Admin accounts cannot be moderated.", code="cannot_moderate_admin"
        )
