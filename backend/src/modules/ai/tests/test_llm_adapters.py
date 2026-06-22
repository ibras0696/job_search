"""Unit tests for the OpenAI-compatible LLM adapter (offline via MockTransport).

Proves the real HTTP path: request shape, response parsing, status mapping for
complete + healthcheck. No network - httpx is routed through a mock transport.
"""

from __future__ import annotations

import httpx
import pytest

from src.common.exceptions import BadRequestError
from src.modules.ai.llm import openai_compatible as oc
from src.modules.ai.llm.base import Prompt

pytestmark = pytest.mark.asyncio

# Bind the real client before any patching so the factory can not recurse into
# its own patched name.
_RealAsyncClient = httpx.AsyncClient


def _patch_transport(monkeypatch, handler) -> None:
    """Route the adapter's httpx client through a MockTransport handler."""
    def make_client(*_args, **kwargs):
        return _RealAsyncClient(transport=httpx.MockTransport(handler), timeout=kwargs.get("timeout"))

    monkeypatch.setattr(oc.httpx, "AsyncClient", make_client)


async def test_complete_parses_chat_completion(monkeypatch):
    captured: dict = {}

    def handler(request: httpx.Request) -> httpx.Response:
        captured["url"] = str(request.url)
        captured["auth"] = request.headers.get("authorization")
        return httpx.Response(
            200,
            json={
                "model": "gpt-4o",
                "choices": [{"message": {"role": "assistant", "content": "Hello there"}}],
                "usage": {"prompt_tokens": 11, "completion_tokens": 3},
            },
        )

    _patch_transport(monkeypatch, handler)
    result = await oc.OpenAICompatibleProvider().complete(
        Prompt(system="sys", messages=[{"role": "user", "content": "hi"}]),
        model="gpt-4o",
        api_key="sk-test",
        base_url="https://api.openai.com/v1",
    )
    assert result.text == "Hello there"
    assert result.tokens_in == 11
    assert result.tokens_out == 3
    assert captured["url"].endswith("/chat/completions")
    assert captured["auth"] == "Bearer sk-test"


async def test_complete_maps_auth_error(monkeypatch):
    _patch_transport(monkeypatch, lambda _req: httpx.Response(401, json={"error": "bad key"}))
    with pytest.raises(BadRequestError) as exc:
        await oc.OpenAICompatibleProvider().complete(
            Prompt(messages=[{"role": "user", "content": "hi"}]),
            model="gpt-4o",
            api_key="bad",
        )
    assert exc.value.code == "llm_auth_failed"


async def test_healthcheck_status_mapping(monkeypatch):
    provider = oc.OpenAICompatibleProvider()

    _patch_transport(monkeypatch, lambda _req: httpx.Response(200, json={"data": []}))
    ok = await provider.healthcheck(api_key="sk-test", base_url="https://api.openai.com/v1")
    assert ok.ok is True

    _patch_transport(monkeypatch, lambda _req: httpx.Response(401, json={}))
    bad = await provider.healthcheck(api_key="bad")
    assert bad.ok is False
    assert "rejected" in (bad.detail or "").lower()


async def test_missing_api_key_raises():
    with pytest.raises(BadRequestError) as exc:
        await oc.OpenAICompatibleProvider().complete(
            Prompt(messages=[{"role": "user", "content": "hi"}]), model="gpt-4o"
        )
    assert exc.value.code == "missing_secret"
