"""Funnel stages as a pure domain enum (TZ §9.2, CONVENTIONS §1).

The canonical funnel: ``draft -> sent -> viewed -> replied -> invited | rejected
| failed``. Defined here (not in models) so domain rules and the ORM share one
source of truth without the rules depending on SQLAlchemy.
"""

from __future__ import annotations

import enum


class FunnelStage(enum.StrEnum):
    """Lifecycle stage of an application in the funnel (TZ §9.2)."""

    DRAFT = "draft"
    SENT = "sent"
    VIEWED = "viewed"
    REPLIED = "replied"
    INVITED = "invited"
    REJECTED = "rejected"
    FAILED = "failed"


# Stages that mean the application actually reached the employer (it left the
# draft state and the send succeeded). Used by the autopilot daily-limit counter:
# counting only ``SENT`` would undercount an application that was sent today and
# then advanced (viewed/replied/invited) the same day, letting the daily cap be
# exceeded. ``DRAFT`` was never sent; ``FAILED`` never reached the employer.
SENT_STAGES = frozenset(
    {
        FunnelStage.SENT,
        FunnelStage.VIEWED,
        FunnelStage.REPLIED,
        FunnelStage.INVITED,
        FunnelStage.REJECTED,
    }
)


# Monotonic progress rank for reconciling an application's stage against an
# authoritative external state (e.g. the hh.ru negotiation state read back from
# the employer's chat). Status sync only *advances* a stage (never regresses it),
# so a stale or out-of-order read can never knock an application back down the
# funnel. ``INVITED`` outranks ``REJECTED`` deliberately: an invitation is a
# stronger, later signal, so a lingering discard message never overrides it.
# ``FAILED`` is not a sync target (the send never reached the employer).
STAGE_RANK: dict[FunnelStage, int] = {
    FunnelStage.DRAFT: 0,
    FunnelStage.FAILED: 0,
    FunnelStage.SENT: 1,
    FunnelStage.VIEWED: 2,
    FunnelStage.REPLIED: 3,
    FunnelStage.REJECTED: 4,
    FunnelStage.INVITED: 5,
}


def advances(current: FunnelStage, candidate: FunnelStage) -> bool:
    """True when moving ``current -> candidate`` is forward progress (sync only)."""
    return STAGE_RANK[candidate] > STAGE_RANK[current]
