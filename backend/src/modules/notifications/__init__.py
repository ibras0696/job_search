"""WebSocket + in-app notification feed (TZ §13).

Public surface other modules import:

- ``NotificationsService`` / ``NotificationType`` to raise notifications.
- ``connection_manager`` is internal; callers go through the service so the
  notification is persisted and pushed in one place.
"""

from __future__ import annotations

from src.modules.notifications.models import NotificationType
from src.modules.notifications.service import NotificationsService

__all__ = ["NotificationType", "NotificationsService"]
