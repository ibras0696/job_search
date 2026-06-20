"""Email delivery adapters for notifications (CONVENTIONS §4, OCP/DIP).

The service depends on the ``EmailSender`` Protocol, never on a concrete sender.
A real SMTP adapter is added later as a new file and swapped in via the default
getter; the core stays untouched.
"""

from __future__ import annotations

from src.modules.notifications.email.base import EmailMessage, EmailSender
from src.modules.notifications.email.logging_sender import LoggingEmailSender, get_default_sender

__all__ = ["EmailMessage", "EmailSender", "LoggingEmailSender", "get_default_sender"]
