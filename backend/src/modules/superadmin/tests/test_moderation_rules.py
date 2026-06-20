"""Unit tests for the pure moderation rules (CONVENTIONS §5 - branchy domain).

No DB or network: exercise the allow/deny branches of the moderation state
machine directly. Scenario coverage for the full HTTP flow lives in
``test_superadmin_flow.py``.
"""

from __future__ import annotations

import pytest

from src.common.exceptions import ConflictError, ForbiddenError
from src.modules.auth.models import UserRole, UserStatus
from src.modules.superadmin.domain.moderation import (
    ensure_approvable,
    ensure_blockable,
    ensure_unblockable,
)


def test_approve_allows_pending_seeker():
    ensure_approvable(UserStatus.PENDING, UserRole.SEEKER)


@pytest.mark.parametrize("status", [UserStatus.ACTIVE, UserStatus.BLOCKED])
def test_approve_rejects_non_pending(status):
    with pytest.raises(ConflictError) as exc:
        ensure_approvable(status, UserRole.SEEKER)
    assert exc.value.code == "not_pending"


def test_block_allows_active_and_pending():
    ensure_blockable(UserStatus.ACTIVE, UserRole.SEEKER)
    ensure_blockable(UserStatus.PENDING, UserRole.SEEKER)


def test_block_rejects_already_blocked():
    with pytest.raises(ConflictError) as exc:
        ensure_blockable(UserStatus.BLOCKED, UserRole.SEEKER)
    assert exc.value.code == "already_blocked"


def test_unblock_allows_blocked():
    ensure_unblockable(UserStatus.BLOCKED, UserRole.SEEKER)


@pytest.mark.parametrize("status", [UserStatus.ACTIVE, UserStatus.PENDING])
def test_unblock_rejects_non_blocked(status):
    with pytest.raises(ConflictError) as exc:
        ensure_unblockable(status, UserRole.SEEKER)
    assert exc.value.code == "not_blocked"


@pytest.mark.parametrize(
    "guard",
    [ensure_approvable, ensure_blockable, ensure_unblockable],
)
def test_admin_target_is_never_moderatable(guard):
    with pytest.raises(ForbiddenError) as exc:
        guard(UserStatus.PENDING, UserRole.SUPERADMIN)
    assert exc.value.code == "cannot_moderate_admin"
