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
