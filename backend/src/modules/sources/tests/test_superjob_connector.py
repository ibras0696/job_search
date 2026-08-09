"""Scenario tests for the SuperJob cookie-session parsing connector.

External HTTP is mocked at the ``SjWebClient`` boundary (``search_vacancies`` +
``get_vacancy_page``), never the network. Proves the connector flattens the
jsapi3 compound doc into ``VacancyDTO``s, enriches salary from the page meta,
and reports apply as unsupported instead of silently pretending to send.
"""

from __future__ import annotations

from typing import ClassVar

import pytest

from src.modules.sj_web.client import SjApplyResult, SjWebClient
from src.modules.sources.connectors.base import SearchQuery
from src.modules.sources.connectors.superjob import SuperJobConnector

pytestmark = pytest.mark.asyncio


class _Cred:
    payload: ClassVar = {"cookies_json": '{"sat":"tok-1"}', "user_agent": "TestAgent/1.0"}
    meta: ClassVar = {"sj_resume_id": "56636149"}


_ONE_PAGE = {
    "meta": {"total": 1},
    "data": [
        {
            "id": "51824510",
            "type": "vacancy",
            "relationships": {
                "profession": {"data": {"id": "1", "type": "profession"}},
                "town": {"data": {"id": "4", "type": "town"}},
                "company": {"data": {"id": "9", "type": "company"}},
            },
        }
    ],
    "included": [
        {"type": "profession", "id": "1", "attributes": {"label": "Python Backend"}},
        {"type": "town", "id": "4", "attributes": {"name": "Москва"}},
        {"type": "company", "id": "9", "attributes": {"title": "Acme"}},
    ],
}


async def test_search_flattens_jsapi3_into_vacancy_dtos(monkeypatch):
    captured: dict = {}

    async def _fake_search(self, keywords, *, limit, offset, filters=None):  # noqa: ARG001
        captured["keywords"] = keywords
        captured["cookies"] = self._cookies
        captured["filters"] = filters
        return _ONE_PAGE if offset == 0 else {"data": []}

    monkeypatch.setattr(SjWebClient, "search_vacancies", _fake_search)

    connector = SuperJobConnector()
    items = await connector.search(
        SearchQuery(
            role="Python", stack=["Django", "FastAPI", "Kafka"], salary_from=150000, location="4"
        ),
        credential=_Cred(),
    )

    # role + at most 2 stack terms, never the whole stack (avoids over-narrowing).
    assert captured["keywords"] == "Python Django FastAPI"
    assert captured["cookies"] == {"sat": "tok-1"}
    # salary_from -> filters[payment], numeric location -> filters[town].
    assert captured["filters"] == {"payment": 150000, "town": "4"}
    assert len(items) == 1
    v = items[0]
    assert v.source == "superjob"
    assert v.external_id == "51824510"
    assert v.title == "Python Backend"
    assert v.company == "Acme"
    assert v.url == "https://www.superjob.ru/vakansii/x-51824510.html"
    assert v.raw["city"] == "Москва"
    # Salary is not in the search response - it stays None until enrichment.
    assert v.salary_from is None


async def test_fetch_description_enriches_from_page_meta(monkeypatch):
    async def _fake_page(self, vacancy_id):  # noqa: ARG001
        return (
            '<meta property="og:description" content="Вакансия Разработчик в '
            'компании Acme, зарплата 45 000 - 80 000 руб, опубликована 13.07.2026.">'
        )

    monkeypatch.setattr(SjWebClient, "get_vacancy_page", _fake_page)

    connector = SuperJobConnector()
    desc = await connector.fetch_description("51824510", credential=_Cred())
    assert desc is not None
    assert "45 000" in desc


async def test_fetch_description_degrades_gracefully(monkeypatch):
    from src.common.exceptions import BadRequestError

    async def _fake_page(self, vacancy_id):  # noqa: ARG001
        raise BadRequestError("boom", code="sj_web_request_failed")

    monkeypatch.setattr(SjWebClient, "get_vacancy_page", _fake_page)

    connector = SuperJobConnector()
    assert await connector.fetch_description("1", credential=_Cred()) is None


async def test_apply_sends_cvapplication_and_delivers_cover_into_chat(monkeypatch):
    captured: dict = {}

    async def _fake_apply(self, vacancy_id, resume_id):  # noqa: ARG001
        captured["apply"] = (vacancy_id, resume_id)
        return SjApplyResult(ok=True, chat_id="74134845")

    async def _fake_msg(self, chat_id, text):  # noqa: ARG001
        captured["msg"] = (chat_id, text)
        return {}

    monkeypatch.setattr(SjWebClient, "create_application", _fake_apply)
    monkeypatch.setattr(SjWebClient, "send_chat_message", _fake_msg)

    connector = SuperJobConnector()
    result = await connector.apply("51699533", "Здравствуйте!", credential=_Cred())

    assert result.ok is True
    assert result.external_ref == "74134845"
    # resume id comes from credential meta; cover letter goes to the opened chat.
    assert captured["apply"] == ("51699533", "56636149")
    assert captured["msg"] == ("74134845", "Здравствуйте!")


async def test_apply_without_resume_id_fails_clearly():
    from src.common.exceptions import BadRequestError

    class _NoResume:
        payload: ClassVar = {"cookies_json": "{}"}
        meta: ClassVar = {}

    connector = SuperJobConnector()
    with pytest.raises(BadRequestError) as exc:
        await connector.apply("1", None, credential=_NoResume())
    assert exc.value.code == "sj_web_resume_id_missing"


async def test_fetch_applied_vacancy_ids_strips_resume_prefix(monkeypatch):
    pages = [
        {"data": [{"id": "56636149_111"}, {"id": "56636149_222"}]},
        {"data": []},
    ]

    async def _fake_list(self, *, limit, offset):  # noqa: ARG001
        return pages[0] if offset == 0 else pages[1]

    monkeypatch.setattr(SjWebClient, "list_responses", _fake_list)

    connector = SuperJobConnector()
    ids = await connector.fetch_applied_vacancy_ids(credential=_Cred())
    # vacancy id is the part after "<resumeId>_".
    assert ids == {"111", "222"}


async def test_apply_reports_already_applied(monkeypatch):
    async def _fake_apply(self, vacancy_id, resume_id):  # noqa: ARG001
        return SjApplyResult(ok=False, already_applied=True, detail="already_applied")

    monkeypatch.setattr(SjWebClient, "create_application", _fake_apply)

    connector = SuperJobConnector()
    result = await connector.apply("1", None, credential=_Cred())
    assert result.ok is False
    assert result.error == "already_applied"


async def test_healthcheck_ok_when_search_works(monkeypatch):
    async def _fake_search(self, keywords, *, limit, offset):  # noqa: ARG001
        return _ONE_PAGE

    monkeypatch.setattr(SjWebClient, "search_vacancies", _fake_search)

    connector = SuperJobConnector()
    ok, detail = await connector.healthcheck(api_key='{"sat":"tok-1"}')
    assert ok is True
    assert detail


async def test_healthcheck_fails_without_a_session():
    connector = SuperJobConnector()
    ok, detail = await connector.healthcheck(api_key="")
    assert ok is False
    assert detail
