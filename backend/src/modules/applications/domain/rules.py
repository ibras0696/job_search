"""Pure funnel transition rules - no I/O (CONVENTIONS §1, TZ §9.2).

Answers *"is this stage move allowed?"*. Pure functions, unit-testable without
a DB or network. The service orchestrates and persists; the validity lives here.

Funnel: draft -> sent -> viewed -> replied -> invited | rejected | failed.
Terminal stages (invited, rejected, failed) accept no further transitions.
"""

from __future__ import annotations

from src.common.exceptions import BadRequestError
from src.modules.applications.domain.stages import FunnelStage

# Allowed forward transitions per stage (TZ §9.2). Terminal stages map to ().
_ALLOWED: dict[FunnelStage, tuple[FunnelStage, ...]] = {
    FunnelStage.DRAFT: (FunnelStage.SENT, FunnelStage.FAILED),
    FunnelStage.SENT: (
        FunnelStage.VIEWED,
        FunnelStage.REPLIED,
        FunnelStage.REJECTED,
        FunnelStage.FAILED,
    ),
    FunnelStage.VIEWED: (
        FunnelStage.REPLIED,
        FunnelStage.REJECTED,
        FunnelStage.FAILED,
    ),
    FunnelStage.REPLIED: (FunnelStage.INVITED, FunnelStage.REJECTED),
    FunnelStage.INVITED: (),
    FunnelStage.REJECTED: (),
    FunnelStage.FAILED: (),
}


def is_terminal(stage: FunnelStage) -> bool:
    """True when no further transition is allowed from ``stage``."""
    return not _ALLOWED[stage]


def can_transition(current: FunnelStage, target: FunnelStage) -> bool:
    """Pure predicate: may an application move ``current -> target``?"""
    return target in _ALLOWED[current]


def ensure_transition(current: FunnelStage, target: FunnelStage) -> None:
    """Raise ``BadRequestError`` if ``current -> target`` is not allowed (TZ §9.2)."""
    if current == target:
        raise BadRequestError(
            f"Application is already at stage {current.value!r}.",
            code="stage_unchanged",
        )
    if not can_transition(current, target):
        raise BadRequestError(
            f"Illegal funnel transition {current.value!r} -> {target.value!r}.",
            code="illegal_transition",
        )
