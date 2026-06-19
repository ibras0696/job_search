"""ORM models for the `users` module (TZ §5.2).

The identity table is owned by `auth` (``auth.models.User``); this module
re-exports it so layering stays explicit and no duplicate table is defined (DRY).
"""

from __future__ import annotations

from src.modules.auth.models import User

__all__ = ["User"]
