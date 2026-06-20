"""No-op logging email sender - the default until real SMTP lands (CONVENTIONS §4).

Implements ``EmailSender`` by recording the intent in the log. Wiring a real
SMTP/provider adapter is a new file plus a swap of ``get_default_sender`` - the
service never changes (OCP).
"""

from __future__ import annotations

import logging
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from src.modules.notifications.email.base import EmailMessage, EmailSender

logger = logging.getLogger(__name__)


class LoggingEmailSender:
    """Default ``EmailSender``: logs instead of sending (no network)."""

    async def send(self, message: EmailMessage) -> None:
        logger.info(
            "email.noop to=%s subject=%s",
            message.to,
            message.subject,
        )


_default_sender: EmailSender = LoggingEmailSender()


def get_default_sender() -> EmailSender:
    """Return the process-wide default email sender (DIP injection point)."""
    return _default_sender
