"""Consent and audit-action enums for the `compliance` module (TZ §5.12, §10).

Pure value objects: no I/O, no framework. Kept here so the domain rules, ORM
models and schemas all share one source of truth (CONVENTIONS §1).
"""

from __future__ import annotations

import enum


class ConsentType(enum.StrEnum):
    """A kind of 152-FZ consent a user may grant or revoke (TZ §10)."""

    PERSONAL_DATA = "personal_data"
    MARKETING = "marketing"
    AUTO_APPLY = "auto_apply"


# Sensitive actions gated behind an active PERSONAL_DATA consent (TZ §10, §5.12).
# Pure mapping: the rule layer reads it, the service enforces it before the op.
_REQUIRED_CONSENT: dict[str, ConsentType] = {
    "application.create": ConsentType.PERSONAL_DATA,
    "application.auto_apply": ConsentType.PERSONAL_DATA,
    "resume.analyze": ConsentType.PERSONAL_DATA,
    "data.export": ConsentType.PERSONAL_DATA,
}
