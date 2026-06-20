"""Email sender contract (CONVENTIONS §4, ISP/DIP).

A minimal interface: one method, one value object. Concrete senders (SMTP, a
provider API, the no-op logger) implement this without the service knowing which.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Protocol, runtime_checkable


@dataclass(frozen=True, slots=True)
class EmailMessage:
    """A single outbound email."""

    to: str
    subject: str
    body: str


@runtime_checkable
class EmailSender(Protocol):
    """Narrow contract for delivering one email (LSP-interchangeable)."""

    async def send(self, message: EmailMessage) -> None: ...
