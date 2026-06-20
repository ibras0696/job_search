"""Pure 152-FZ consent rules - no I/O (CONVENTIONS §1, TZ §10, §5.12).

Answers *"is this consent active?"* and *"does this action need consent?"*.
Pure functions over plain value objects, unit-testable without a DB or network.
The service loads consent rows, projects them to :class:`ConsentState`, and calls
these rules; the validity itself lives here.

A consent is active when its latest record for a type is granted and not revoked.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING

from src.common.exceptions import ForbiddenError
from src.modules.compliance.domain.consent_types import _REQUIRED_CONSENT, ConsentType

if TYPE_CHECKING:
    from collections.abc import Iterable


@dataclass(frozen=True, slots=True)
class ConsentState:
    """A pure projection of one consent record (no ORM, no I/O).

    ``granted`` reflects the stored flag; ``revoked`` is true once the record
    carries a revocation timestamp. An active consent is granted and not revoked.
    """

    consent_type: ConsentType
    granted: bool
    revoked: bool


def is_consent_active(consents: Iterable[ConsentState], consent_type: ConsentType) -> bool:
    """True when ``consents`` holds an active record for ``consent_type``.

    Active means: a record of that type exists, is granted, and is not revoked.
    Missing, not-granted, and revoked records all yield ``False``.
    """
    return any(
        state.consent_type == consent_type and state.granted and not state.revoked
        for state in consents
    )


def required_consent(action: str) -> ConsentType | None:
    """Return the consent type an ``action`` requires, or ``None`` if ungated."""
    return _REQUIRED_CONSENT.get(action)


def requires_consent(action: str) -> bool:
    """True when ``action`` may run only with an active consent (TZ §10)."""
    return action in _REQUIRED_CONSENT


def ensure_consent(consents: Iterable[ConsentState], action: str) -> None:
    """Raise ``ForbiddenError`` if ``action`` needs a consent that is not active.

    No-op for ungated actions. The error code is stable so callers and the
    frontend can react (prompt the user to grant consent) without parsing text.
    """
    needed = required_consent(action)
    if needed is None:
        return
    if not is_consent_active(list(consents), needed):
        raise ForbiddenError(
            f"Action {action!r} requires an active {needed.value!r} consent.",
            code="consent_required",
        )
