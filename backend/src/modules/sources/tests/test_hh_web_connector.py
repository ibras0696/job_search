"""Scenario tests for the hh_web auto-apply connector (CONVENTIONS §5).

Proves ``HhWebSourceConnector`` is reachable through the standard search +
apply pipelines exactly like any other source, once a cookie-session
credential (with a stored ``hh_resume_id``) is connected - the whole point of
wiring it into the registry is that autopilot/search need zero special-casing.
External HTTP is mocked at the ``HhWebClient`` boundary (``search_vacancies``
for search, ``apply`` for apply), never the network itself.
"""

from __future__ import annotations

import pytest
from sqlalchemy import select, update

from src.modules.auth.models import User, UserStatus
from src.modules.hh_web.client import HhWebApplyResult, HhWebClient
from src.modules.sources.connectors.hh_web import HhWebSourceConnector

pytestmark = pytest.mark.asyncio

_PASSWORD = "Sup3rSecret!"
_FAKE_CURL = (
    "curl 'https://hh.ru/' "
    "-H 'cookie: hhtoken=tok-1; hhrole=anonymous; hhuid=uid-1; _xsrf=xsrf-1' "
    "-H 'user-agent: TestAgent/1.0'"
)


async def _active_token(client, db_session, email: str) -> str:
    await client.post(
        "/api/v1/auth/register",
        json={"email": email, "password": _PASSWORD},
    )
    user = (await db_session.execute(select(User).where(User.email == email))).scalar_one()
    await db_session.execute(
        update(User).where(User.id == user.id).values(status=UserStatus.ACTIVE)
    )
    await db_session.commit()
    res = await client.post(
        "/api/v1/auth/login",
        json={"email": email, "password": _PASSWORD, "remember": False},
    )
    return res.json()["data"]["access_token"]


async def _connect_hh_web(client, auth: dict[str, str], *, hh_resume_id: str | None) -> None:
    res = await client.post(
        "/api/v1/hh-web/session",
        headers=auth,
        json={"raw": _FAKE_CURL, "hh_resume_id": hh_resume_id},
    )
    assert res.status_code == 200, res.text


_FAKE_SEARCH_HTML = (
    '<html><script>window.state = {"vacancySearchResult":{"vacancies":['
    '{"vacancyId":1,"name":"Backend Python","company":{"visibleName":"Acme"},'
    '"compensation":{"from":100000,"to":200000,"currencyCode":"RUR"}}'
    "]}};</script></html>"
)


async def test_search_uses_the_cookie_session_not_the_anonymous_api(monkeypatch):
    """search() goes through the owner's cookie session (chat/apply's proven path).

    It must NOT hit the anonymous api.hh.ru - that was the original design and
    it turned out to fail independently of IP/VPN state while the cookie-backed
    chat/apply calls kept working, proving hh.ru treats the two very differently.
    """
    captured: dict = {}

    async def _fake_search_vacancies(self, params):
        captured["params"] = params
        captured["cookies"] = self._cookies
        return _FAKE_SEARCH_HTML

    monkeypatch.setattr(HhWebClient, "search_vacancies", _fake_search_vacancies)

    from typing import ClassVar

    from src.modules.sources.connectors.base import SearchQuery

    class _FakeCredential:
        payload: ClassVar = {"cookies_json": '{"hhtoken":"tok-1"}', "user_agent": "TestAgent/1.0"}
        meta: ClassVar = {}

    connector = HhWebSourceConnector()
    items = await connector.search(SearchQuery(role="Python"), credential=_FakeCredential())

    assert captured["params"]["text"] == "Python"
    assert captured["cookies"] == {"hhtoken": "tok-1"}
    assert len(items) == 1
    assert items[0].source == "hh_web"
    assert items[0].title == "Backend Python"
    assert items[0].company == "Acme"
    assert items[0].url == "https://hh.ru/vacancy/1"
    assert items[0].salary_from == 100000
    assert items[0].currency == "RUR"


async def test_search_without_a_connected_session_still_tries_anonymously(monkeypatch):
    """No credential yet - search falls back to an empty cookie jar, not an error."""

    async def _fake_search_vacancies(self, params):
        assert self._cookies == {}
        assert params["text"] == "Python"
        return _FAKE_SEARCH_HTML

    monkeypatch.setattr(HhWebClient, "search_vacancies", _fake_search_vacancies)

    from src.modules.sources.connectors.base import SearchQuery

    connector = HhWebSourceConnector()
    items = await connector.search(SearchQuery(role="Python"), credential=None)
    assert len(items) == 1


async def test_search_raises_clearly_on_anti_bot_challenge_page(monkeypatch):
    """A page without the expected vacancy JSON is reported, not silently empty."""

    async def _fake_search_vacancies(self, params):  # noqa: ARG001 - bound as HhWebClient.search_vacancies
        return "<html>Проверка браузера...</html>"

    monkeypatch.setattr(HhWebClient, "search_vacancies", _fake_search_vacancies)

    from src.common.exceptions import BadRequestError
    from src.modules.sources.connectors.base import SearchQuery

    connector = HhWebSourceConnector()
    with pytest.raises(BadRequestError) as exc:
        await connector.search(SearchQuery(role="Python"), credential=None)
    assert exc.value.code == "hh_web_search_unparseable"


async def test_healthcheck_reports_ok_when_the_session_still_works(monkeypatch):
    async def _fake_list_chats(self):  # noqa: ARG001 - bound as HhWebClient.list_chats
        return {"chats": {"items": []}}

    monkeypatch.setattr(HhWebClient, "list_chats", _fake_list_chats)

    connector = HhWebSourceConnector()
    ok, detail = await connector.healthcheck(api_key='{"hhtoken":"tok-1"}')
    assert ok is True
    assert detail


async def test_healthcheck_reports_failure_when_hh_ru_rejects_the_cookies(monkeypatch):
    from src.common.exceptions import BadRequestError as _BadRequestError

    async def _fake_list_chats(self):  # noqa: ARG001 - bound as HhWebClient.list_chats
        raise _BadRequestError("Failed to list hh.ru chats: hh.ru returned 403.", code="hh_web_request_failed")

    monkeypatch.setattr(HhWebClient, "list_chats", _fake_list_chats)

    connector = HhWebSourceConnector()
    ok, detail = await connector.healthcheck(api_key='{"hhtoken":"tok-1"}')
    assert ok is False
    assert "403" in detail


async def test_healthcheck_without_a_session_is_a_clear_failure_not_a_crash():
    connector = HhWebSourceConnector()
    ok, detail = await connector.healthcheck(api_key="")
    assert ok is False
    assert detail


async def test_credential_test_endpoint_runs_the_real_hh_web_healthcheck(
    client, db_session, random_email, monkeypatch
):
    """POST /credentials/{id}/test must reach HhWebSourceConnector.healthcheck,
    not report 'not implemented' - this was the actual bug: /sources/{id}/test
    always failed because the generic test plumbing had no hh_web wiring."""
    token = await _active_token(client, db_session, random_email)
    auth = {"Authorization": f"Bearer {token}"}
    await _connect_hh_web(client, auth, hh_resume_id="abc123")

    async def _fake_list_chats(self):  # noqa: ARG001 - bound as HhWebClient.list_chats
        return {"chats": {"items": []}}

    monkeypatch.setattr(HhWebClient, "list_chats", _fake_list_chats)

    from sqlalchemy import select as sa_select

    from src.modules.credentials.models import Credential

    cred = (
        await db_session.execute(sa_select(Credential).where(Credential.provider == "hh_web"))
    ).scalar_one()

    res = await client.post(f"/api/v1/credentials/{cred.id}/test", headers=auth)
    assert res.status_code == 200, res.text
    result = res.json()["data"]
    assert result["is_valid"] is True


async def test_apply_without_resume_id_fails_clearly(client, db_session, random_email):
    token = await _active_token(client, db_session, random_email)
    auth = {"Authorization": f"Bearer {token}"}
    await _connect_hh_web(client, auth, hh_resume_id=None)

    from sqlalchemy import select as sa_select

    from src.modules.credentials.models import Credential

    cred = (
        await db_session.execute(sa_select(Credential).where(Credential.provider == "hh_web"))
    ).scalar_one()
    payload = {"cookies_json": '{"hhtoken":"tok-1","_xsrf":"xsrf-1"}'}

    class _FakeCredential:
        def __init__(self) -> None:
            self.payload = payload
            self.meta = cred.meta

    connector = HhWebSourceConnector()
    from src.common.exceptions import BadRequestError

    with pytest.raises(BadRequestError) as exc:
        await connector.apply("12345", "Hello!", credential=_FakeCredential())
    assert exc.value.code == "hh_web_resume_id_missing"


async def test_apply_end_to_end_through_applications_pipeline(
    client, db_session, random_email, monkeypatch
):
    """The full otklik pipeline resolves hh_web from the registry and applies."""
    token = await _active_token(client, db_session, random_email)
    auth = {"Authorization": f"Bearer {token}"}
    await _connect_hh_web(client, auth, hh_resume_id="abc123resumehash")

    await client.post(
        "/api/v1/credentials",
        headers=auth,
        json={"kind": "llm", "provider": "anthropic", "payload": {"api_key": "sk-test-ABCD1234"}},
    )
    resume_res = await client.post(
        "/api/v1/resumes",
        headers=auth,
        json={"title": "CV", "source_kind": "text", "raw_text": "10 years Python."},
    )
    resume_id = resume_res.json()["data"]["id"]

    async def _fake_generate(**_kwargs):
        from src.modules.ai.cover_letter import CoverLetter

        return CoverLetter(text="Generated letter.", model="claude-opus-4-8")

    monkeypatch.setattr(
        "src.modules.applications.services.collaborators.generate_cover_letter", _fake_generate
    )

    captured: dict = {}

    async def _fake_client_apply(self, vacancy_id, resume_hash, cover_letter):  # noqa: ARG001
        captured["vacancy_id"] = vacancy_id
        captured["resume_hash"] = resume_hash
        captured["cover_letter"] = cover_letter
        return HhWebApplyResult(ok=True)

    monkeypatch.setattr(HhWebClient, "apply", _fake_client_apply)

    res = await client.post(
        "/api/v1/applications/apply",
        headers=auth,
        json={
            "resume_id": resume_id,
            "source": "hh_web",
            "vacancy_id": "999888",
            "vacancy_title": "Backend Engineer",
            "vacancy_text": "Python role.",
            "auto_apply": True,
        },
    )
    assert res.status_code == 200, res.text
    data = res.json()["data"]
    assert data["stage"] == "sent"

    # The connector resolved the stored hh_resume_id automatically - no manual input.
    assert captured["vacancy_id"] == "999888"
    assert captured["resume_hash"] == "abc123resumehash"
    assert captured["cover_letter"] == "Generated letter."


async def test_apply_reports_test_required_without_guessing_answers(
    client, db_session, random_email, monkeypatch
):
    """hh.ru asking extra questions is surfaced as a clean failure, not a guess."""
    token = await _active_token(client, db_session, random_email)
    auth = {"Authorization": f"Bearer {token}"}
    await _connect_hh_web(client, auth, hh_resume_id="abc123resumehash")
    await client.post(
        "/api/v1/credentials",
        headers=auth,
        json={"kind": "llm", "provider": "anthropic", "payload": {"api_key": "sk-test-ABCD1234"}},
    )
    resume_res = await client.post(
        "/api/v1/resumes",
        headers=auth,
        json={"title": "CV", "source_kind": "text", "raw_text": "10 years Python."},
    )
    resume_id = resume_res.json()["data"]["id"]

    async def _fake_generate(**_kwargs):
        from src.modules.ai.cover_letter import CoverLetter

        return CoverLetter(text="Generated letter.", model="claude-opus-4-8")

    monkeypatch.setattr(
        "src.modules.applications.services.collaborators.generate_cover_letter", _fake_generate
    )

    async def _fake_client_apply(self, vacancy_id, resume_hash, cover_letter):  # noqa: ARG001
        return HhWebApplyResult(ok=False, needs_additional_info=True, detail="maybe a test")

    monkeypatch.setattr(HhWebClient, "apply", _fake_client_apply)

    res = await client.post(
        "/api/v1/applications/apply",
        headers=auth,
        json={
            "resume_id": resume_id,
            "source": "hh_web",
            "vacancy_id": "999888",
            "vacancy_title": "Backend Engineer",
            "vacancy_text": "Python role.",
            "auto_apply": True,
        },
    )
    assert res.status_code == 409, res.text
    # A vacancy needing a test/questionnaire surfaces its own specific reason now,
    # not the generic source_apply_failed - so the user sees WHY it was skipped.
    assert res.json()["error"]["code"] == "requires_test"
