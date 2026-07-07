"""Pure ordering rules for the apply pipeline - no I/O (CONVENTIONS §1, TZ §9).

Answers *"in what order, and is the move legal?"* for sending an application,
without touching a DB, the network, or any framework. The apply service loads
the row and orchestrates side effects; the rules about *what must hold* live here.

The send step is just a funnel move ``draft -> sent`` (or ``draft -> failed`` when
the source rejects), so it reuses the canonical transition table in ``rules`` -
there is one source of truth for legal funnel moves (DRY).
"""

from __future__ import annotations

from src.common.exceptions import BadRequestError
from src.modules.applications.domain import rules
from src.modules.applications.domain.stages import FunnelStage


def ensure_sendable(stage: FunnelStage) -> None:
    """Raise ``BadRequestError`` unless an application may be sent from ``stage``.

    Only a ``draft`` can be sent: a row already past draft has been acted on, and
    terminal stages accept nothing further. This guards the pipeline entry point
    so a double-send or a send of a finished application is rejected up front.
    """
    if stage is not FunnelStage.DRAFT:
        raise BadRequestError(
            f"Only a draft application can be sent (current stage {stage.value!r}).",
            code="application_not_draft",
        )


def stage_after_apply(*, accepted: bool) -> FunnelStage:
    """Resolve the funnel stage a draft moves to after a source apply attempt.

    ``draft -> sent`` on success, ``draft -> failed`` on rejection. Both are legal
    forward moves in the canonical table, so we assert that here rather than
    duplicating the table; an illegal mapping would surface as a programmer error.
    """
    target = FunnelStage.SENT if accepted else FunnelStage.FAILED
    if not rules.can_transition(FunnelStage.DRAFT, target):
        raise BadRequestError(
            f"Funnel move draft -> {target.value!r} is not allowed.",
            code="illegal_transition",
        )
    return target
