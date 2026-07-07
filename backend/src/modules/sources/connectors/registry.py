"""Connector registry: ``source name -> connector`` (TZ §8.1, §8.5).

Adding a source = one registration line. `GET /sources` reads capabilities +
onboarding metadata from here so links live in one place (OCP).
"""

from __future__ import annotations

from typing import TYPE_CHECKING

from src.common.exceptions import BadRequestError
from src.modules.sources.connectors.habr import HabrConnector
from src.modules.sources.connectors.hh import HHConnector
from src.modules.sources.connectors.hh_web import HhWebSourceConnector
from src.modules.sources.connectors.linkedin import LinkedInConnector
from src.modules.sources.connectors.remoteok import RemoteOKConnector
from src.modules.sources.connectors.superjob import SuperJobConnector

if TYPE_CHECKING:
    from src.modules.sources.connectors.base import SourceConnector

_REGISTRY: dict[str, SourceConnector] = {
    "hh":        HHConnector(),
    "hh_web":    HhWebSourceConnector(),
    "superjob":  SuperJobConnector(),
    "habr":      HabrConnector(),
    "remoteok":  RemoteOKConnector(),
    "linkedin":  LinkedInConnector(),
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
