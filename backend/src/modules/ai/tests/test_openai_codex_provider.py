"""Offline tests for OpenAI Account / Codex OAuth adapter."""

from __future__ import annotations

import httpx
import pytest

from src.common.exceptions import BadRequestError
from src.modules.ai.llm.base import Prompt
from src.modules.ai.llm.openai_codex import OpenAICodexProvider

pytestmark = pytest.mark.asyncio


class _FakeClient:
    def __init__(self, *, timeout=None):
        self.timeout = timeout

    async def __aenter__(self):
        return self

    async def __aexit__(self, *_args):
        return None

    async def get(self, url, *, headers):
        _REQUESTS.append(("GET", url, None, headers))
        return _RESPONSES.pop(0)

    async def post(self, url, *, json, headers):
        _REQUESTS.append(("POST", url, json, headers))
        return _RESPONSES.pop(0)


_REQUESTS: list[tuple[str, str, dict | None, dict]] = []
_RESPONSES: list[httpx.Response] = []


def _mock_http(monkeypatch, *responses: httpx.Response) -> None:
    _REQUESTS.clear()
    _RESPONSES[:] = list(responses)
    monkeypatch.setattr("src.modules.ai.llm.openai_codex.httpx.AsyncClient", _FakeClient)


async def test_healthcheck_calls_codex_responses(monkeypatch):
    _mock_http(monkeypatch, httpx.Response(200, text='data: {"type":"response.output_text.delta","delta":"ok"}\n\n'))

    status = await OpenAICodexProvider().healthcheck(api_key="oauth-token", account_id="acct-1")

    assert status.ok is True
    method, url, body, headers = _REQUESTS[0]
    assert method == "POST"
    assert url == "https://chatgpt.com/backend-api/codex/responses"
    assert body["model"] == "gpt-5.4"
    assert body["stream"] is True
    assert headers["Authorization"] == "Bearer oauth-token"
    assert headers["chatgpt-account-id"] == "acct-1"
    assert headers["originator"] == "openclaw"
    assert headers["OpenAI-Beta"] == "responses=experimental"


async def test_complete_calls_responses_and_parses_output_text(monkeypatch):
    _mock_http(
        monkeypatch,
        httpx.Response(
            200,
            json={
                "model": "gpt-test",
                "output_text": "hello",
                "usage": {"input_tokens": 3, "output_tokens": 2},
            },
        ),
    )

    result = await OpenAICodexProvider().complete(
        Prompt(system="sys", messages=[{"role": "user", "content": "hi"}]),
        model="gpt-test",
        api_key="oauth-token",
        account_id="acct-1",
    )

    assert result.text == "hello"
    assert result.tokens_in == 3
    assert result.tokens_out == 2
    method, url, body, headers = _REQUESTS[0]
    assert method == "POST"
    assert url == "https://chatgpt.com/backend-api/codex/responses"
    assert body["model"] == "gpt-test"
    assert body["stream"] is True
    assert body["instructions"] == "sys"
    assert body["input"] == [
        {"role": "user", "content": [{"type": "input_text", "text": "hi"}]}
    ]
    assert headers["chatgpt-account-id"] == "acct-1"


async def test_complete_with_session_token_calls_codex_backend(monkeypatch):
    _mock_http(monkeypatch, httpx.Response(200, json={"model": "gpt-test", "output_text": "hi"}))

    result = await OpenAICodexProvider().complete(
        Prompt(messages=[{"role": "user", "content": "hi"}]),
        model="gpt-test",
        api_key="oauth-token",
        account_id="acct-1",
        session_token="session-token",
    )

    assert result.text == "hi"
    method, url, body, _headers = _REQUESTS[0]
    assert method == "POST"
    assert url == "https://chatgpt.com/backend-api/codex/responses"
    assert body["model"] == "gpt-test"
    assert body["stream"] is True
    assert body["input"] == [
        {"role": "user", "content": [{"type": "input_text", "text": "hi"}]}
    ]


async def test_complete_rejects_auth_error(monkeypatch):
    _mock_http(monkeypatch, httpx.Response(403, json={"error": {"message": "bad token"}}))

    with pytest.raises(BadRequestError) as exc:
        await OpenAICodexProvider().complete(
            Prompt(messages=[{"role": "user", "content": "hi"}]),
            model="gpt-test",
            api_key="oauth-token",
        )

    assert exc.value.code == "llm_auth_failed"
