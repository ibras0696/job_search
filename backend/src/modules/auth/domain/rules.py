"""Pure auth business rules - no I/O (CONVENTIONS §1).

Answers *"what is the rule?"*: which policy versions are valid, whether a status
may log in, and which refresh TTL a remember-me choice selects. Tested without a
DB (CONVENTIONS §5 unit-test carve-out for tricky pure logic).
"""

from __future__ import annotations

from src.common.exceptions import BadRequestError, ForbiddenError
from src.modules.auth.models import UserStatus

# Current 152-FZ policy version users must consent to (TZ §10, §5.12).
CURRENT_POLICY_VERSION = "1.0"

# Stable, machine-readable codes the FE keys its messaging off (TZ §5.1).
CODE_ACCOUNT_PENDING = "account_pending"
CODE_ACCOUNT_BLOCKED = "account_blocked"
CODE_INVALID_CREDENTIALS = "invalid_credentials"
CODE_CONSENT_REQUIRED = "consent_required"
CODE_EMAIL_TAKEN = "email_taken"


def validate_consent_version(consent_version: str) -> None:
    """Reject registration unless the accepted policy matches the current one."""
    if consent_version != CURRENT_POLICY_VERSION:
        raise BadRequestError(
            f"Consent version {consent_version!r} is not the current policy "
            f"({CURRENT_POLICY_VERSION!r}).",
            code=CODE_CONSENT_REQUIRED,
        )


def assert_can_login(status: UserStatus) -> None:
    """Status gate (TZ §3): only ``active`` accounts may obtain a session."""
    if status is UserStatus.ACTIVE:
        return
    if status is UserStatus.PENDING:
        raise ForbiddenError(
            "Your account is awaiting moderation approval.", code=CODE_ACCOUNT_PENDING
        )
    raise ForbiddenError("Your account has been blocked.", code=CODE_ACCOUNT_BLOCKED)


def select_refresh_ttl(remember: bool, *, short_ttl: int, remember_ttl: int) -> int:
    """Remember-me TTL selection (TZ §5.1): long refresh when remembered."""
    return remember_ttl if remember else short_ttl
