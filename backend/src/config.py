"""Application configuration access point.

Import `settings` everywhere; never read ENV directly elsewhere (CONVENTIONS §7).
"""

from __future__ import annotations

from functools import lru_cache

from src.config_contract import Settings


@lru_cache
def get_settings() -> Settings:
    """Return the process-wide cached settings instance."""
    return Settings()


settings = get_settings()
