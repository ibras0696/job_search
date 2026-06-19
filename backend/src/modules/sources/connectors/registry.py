"""Connector registry: ``source name -> connector`` (TZ §8.1, §8.5).

Adding a source = one registration line. `GET /sources` reads capabilities +
onboarding metadata from here so links live in one place (OCP).
"""

from __future__ import annotations

from typing import TYPE_CHECKING

from src.common.exceptions import BadRequestError
from src.modules.sources.connectors.hh import HHConnector

if TYPE_CHECKING:
    from src.modules.sources.connectors.base import SourceConnector

# source key -> connector instance. SuperJob and aggregators are added later.
_REGISTRY: dict[str, SourceConnector] = {
    "hh": HHConnector(),
}


def get_connector(source: str) -> SourceConnector:
    """Resolve a source key to its connector, or raise a clear error."""
    connector = _REGISTRY.get(source)
    if connector is None:
        raise BadRequestError(f"Unknown source: {source}", code="unknown_source")
    return connector


def all_connectors() -> list[SourceConnector]:
    """Return every registered connector (for `GET /sources`)."""
    return list(_REGISTRY.values())
