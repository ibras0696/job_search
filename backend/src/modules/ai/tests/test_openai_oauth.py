"""Offline tests for the OpenAI device-code OAuth client (HTTP mocked).

No network: an ``httpx.MockTransport`` answers the device-code and token
endpoints so the flow logic (start -> pending -> success -> refresh -> error) is
exercised without hitting auth.openai.com.
"""

from __future__ import annotations

import httpx
import pytest

from src.common.exceptions import BadRequestError
from src.modules.ai.llm import openai_oauth as oauth

pytestmark = pytest.mark.asyncio


def _client(handler) -> httpx.AsyncClient:
    return httpx.AsyncClient(transport=httpx.MockTransport(handler))


async def test_start_device_login_parses_response():
    def handler(request: httpx.Request) -> httpx.Response:
        assert request.url == oauth.DEVICE_CODE_URL
        return httpx.Response(
            200,
            json={
                "device_auth_id": "dev-123",
                "user_code": "WXYZ-9999",
                "interval": 5,
                "expires_in": 900,
            },
        )

    async with _client(handler) as client:
        login = await oauth.start_device_login(client=client)
    assert login.device_code == "dev-123"
    assert login.user_code == "WXYZ-9999"
    assert login.interval == 5


async def test_poll_token_returns_none_while_pending():
    def handler(_request: httpx.Request) -> httpx.Response:
        return httpx.Response(403, json={"error": "authorization_pending"})

    async with _client(handler) as client:
        result = await oauth.poll_token("dev-123", "WXYZ-9999", client=client)
    assert result is None


async def test_poll_token_returns_tokens_on_approval():
    def handler(request: httpx.Request) -> httpx.Response:
        if request.url == oauth.DEVICE_TOKEN_URL:
            return httpx.Response(
                200,
                json={"authorization_code": "auth-code", "code_verifier": "verifier"},
            )
        assert request.url == oauth.TOKEN_URL
        return httpx.Response(
            200,
            json={
                "access_token": "at-abc",
                "refresh_token": "rt-xyz",
                "expires_in": 3600,
                "id_token": "id-123",
            },
        )

    async with _client(handler) as client:
        tokens = await oauth.poll_token("dev-123", "WXYZ-9999", client=client)
    assert tokens is not None
    assert tokens.access_token == "at-abc"
    assert tokens.refresh_token == "rt-xyz"


async def test_refresh_keeps_refresh_token_when_absent():
    def handler(_request: httpx.Request) -> httpx.Response:
        return httpx.Response(200, json={"access_token": "at-new", "expires_in": 3600})

    async with _client(handler) as client:
        tokens = await oauth.refresh_tokens("rt-old", client=client)
    assert tokens.access_token == "at-new"
    assert tokens.refresh_token == "rt-old"  # carried over when not re-issued


async def test_hard_error_is_raised():
    def handler(_request: httpx.Request) -> httpx.Response:
        return httpx.Response(400, json={"error": "invalid_grant"})

    async with _client(handler) as client:
        with pytest.raises(BadRequestError) as exc:
            await oauth.poll_token("dev-123", "WXYZ-9999", client=client)
    assert exc.value.code == "openai_oauth_failed"
