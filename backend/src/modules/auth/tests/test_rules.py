"""Domain unit tests for tricky auth rules (CONVENTIONS §5 carve-out).

Pure logic, no DB: consent validity, status gating, remember-me TTL selection.
"""

from __future__ import annotations

import pytest

from src.common.exceptions import BadRequestError, ForbiddenError
from src.modules.auth.domain import rules
from src.modules.auth.models import UserStatus


def test_consent_version_must_be_current():
    rules.validate_consent_version(rules.CURRENT_POLICY_VERSION)  # no raise
    with pytest.raises(BadRequestError) as exc:
        rules.validate_consent_version("0.0")
    assert exc.value.code == rules.CODE_CONSENT_REQUIRED


def test_status_gate_allows_active_only():
    rules.assert_can_login(UserStatus.ACTIVE)  # no raise
    with pytest.raises(ForbiddenError) as pending:
        rules.assert_can_login(UserStatus.PENDING)
    assert pending.value.code == rules.CODE_ACCOUNT_PENDING
    with pytest.raises(ForbiddenError) as blocked:
        rules.assert_can_login(UserStatus.BLOCKED)
    assert blocked.value.code == rules.CODE_ACCOUNT_BLOCKED


@pytest.mark.parametrize(
    ("remember", "expected"),
    [(True, 2_592_000), (False, 86_400)],
)
def test_remember_me_ttl_selection(remember, expected):
    ttl = rules.select_refresh_ttl(remember, short_ttl=86_400, remember_ttl=2_592_000)
    assert ttl == expected
