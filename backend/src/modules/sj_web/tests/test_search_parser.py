"""Unit tests for the SuperJob jsapi3 compound-document parser."""

from __future__ import annotations

from src.modules.sj_web.domain.search_parser import parse_search, total_count

# A trimmed real-shape JSON:API response: vacancy attributes are empty, the
# human-readable fields live in ``included`` and are referenced by relationships.
_PAYLOAD = {
    "meta": {"total": 42},
    "data": [
        {
            "id": "51824510",
            "type": "vacancy",
            "attributes": {},
            "relationships": {
                "profession": {"data": {"id": "12172", "type": "profession"}},
                "town": {"data": {"id": "4", "type": "town"}},
                "company": {"data": {"id": "11714", "type": "company"}},
            },
        },
        {
            "id": "52092743",
            "type": "vacancy",
            "attributes": {},
            "relationships": {
                "profession": {"data": {"id": "8440", "type": "profession"}},
                "town": {"data": {"id": "99", "type": "town"}},
            },
        },
    ],
    "included": [
        {"type": "profession", "id": "12172", "attributes": {"label": "Администратор баз данных DBA"}},
        {"type": "profession", "id": "8440", "attributes": {"label": "Программист"}},
        {"type": "town", "id": "4", "attributes": {"name": "Москва"}},
        {"type": "town", "id": "99", "attributes": {"name": "Симферополь"}},
        {"type": "company", "id": "11714", "attributes": {"title": "Налог-Сервис", "description": "ФКУ ФНС"}},
    ],
}


def test_flattens_related_resources_onto_each_vacancy():
    rows = parse_search(_PAYLOAD)
    assert [r.external_id for r in rows] == ["51824510", "52092743"]
    first = rows[0]
    assert first.title == "Администратор баз данных DBA"
    assert first.city == "Москва"
    assert first.company == "Налог-Сервис"
    assert first.company_description == "ФКУ ФНС"


def test_vacancy_with_a_missing_relationship_still_returned():
    # Second vacancy has no company relationship - it must not be dropped.
    rows = parse_search(_PAYLOAD)
    second = rows[1]
    assert second.title == "Программист"
    assert second.city == "Симферополь"
    assert second.company is None


def test_total_count_read_from_meta():
    assert total_count(_PAYLOAD) == 42


def test_empty_and_malformed_payloads_do_not_crash():
    assert parse_search({}) == []
    assert parse_search({"data": [{"type": "banner"}]}) == []
    assert total_count({}) is None
