"""Parse SuperJob's ``/jsapi3/0.1/vacancy/`` JSON:API compound document.

The response is a JSON:API compound doc: ``data`` holds vacancy resources whose
attributes are EMPTY - the human-readable fields live in ``included`` related
resources (``profession`` -> title, ``town`` -> city, ``company`` -> name),
referenced from each vacancy's ``relationships``. This flattens that back into
one dict per vacancy. Pure parsing, no I/O (CONVENTIONS §1).
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any


@dataclass(slots=True)
class SjSearchResult:
    """One vacancy row from the search page, joined with its related resources."""

    external_id: str
    title: str
    city: str | None = None
    company: str | None = None
    company_description: str | None = None


def parse_search(payload: dict[str, Any]) -> list[SjSearchResult]:
    """Flatten a JSON:API compound doc into a list of vacancy rows.

    Robust to missing ``included`` entries and empty relationships: a vacancy
    with no resolvable profession still comes back (title empty) rather than
    being dropped, so pagination counts stay honest.
    """
    index = _index_included(payload.get("included"))
    rows: list[SjSearchResult] = []
    for item in payload.get("data") or []:
        if not isinstance(item, dict) or item.get("type") != "vacancy":
            continue
        vac_id = str(item.get("id") or "").strip()
        if not vac_id:
            continue
        rels = item.get("relationships") or {}
        profession = _related(index, rels, "profession")
        town = _related(index, rels, "town")
        company = _related(index, rels, "company")
        rows.append(
            SjSearchResult(
                external_id=vac_id,
                title=str((profession or {}).get("label") or ""),
                city=(town or {}).get("name") or None,
                company=(company or {}).get("title") or None,
                company_description=(company or {}).get("description") or None,
            )
        )
    return rows


def total_count(payload: dict[str, Any]) -> int | None:
    """Total number of matching vacancies (``meta.total``), if present."""
    meta = payload.get("meta")
    if isinstance(meta, dict) and isinstance(meta.get("total"), int):
        return meta["total"]
    return None


def _index_included(included: Any) -> dict[tuple[str, str], dict[str, Any]]:
    """Map ``(type, id) -> attributes`` for every included related resource."""
    index: dict[tuple[str, str], dict[str, Any]] = {}
    if not isinstance(included, list):
        return index
    for res in included:
        if not isinstance(res, dict):
            continue
        rtype, rid = res.get("type"), res.get("id")
        if rtype and rid is not None:
            index[(str(rtype), str(rid))] = res.get("attributes") or {}
    return index


def _related(
    index: dict[tuple[str, str], dict[str, Any]],
    relationships: dict[str, Any],
    name: str,
) -> dict[str, Any] | None:
    """Resolve one relationship name to its included resource's attributes."""
    rel = relationships.get(name)
    if not isinstance(rel, dict):
        return None
    data = rel.get("data")
    if not isinstance(data, dict):
        return None
    key = (str(data.get("type") or name), str(data.get("id") or ""))
    return index.get(key)
