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
