"""OpenAI Account / Codex OAuth adapter.

This is deliberately separate from the OpenAI-compatible API-key adapter.
ChatGPT/Codex sign-in returns OAuth access tokens, not ``sk-`` Platform API
keys. This adapter follows the OpenClaw/Codex ChatGPT Responses transport:
``https://chatgpt.com/backend-api/codex/responses`` with Codex OAuth headers.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

import httpx

from src.common.exceptions import BadRequestError
from src.modules.ai.llm.base import LLMChunk, LLMResult, Prompt, ProviderStatus

if TYPE_CHECKING:
    from collections.abc import AsyncIterator

_CODEX_BASE_URL = "https://chatgpt.com/backend-api/codex"
_TIMEOUT = 90.0
_HEALTH_TIMEOUT = 10.0
_DEFAULT_MODEL = "gpt-5.4"


class OpenAICodexProvider:
    """Adapter for ChatGPT/Codex account access tokens."""

    name = "openai_codex"

    async def complete(self, prompt: Prompt, *, model: str, **opts: Any) -> LLMResult:
        access_token, base_url = _conn(opts)
        body = _body(prompt, model=model, stream=True)
        headers = _headers(
            access_token,
            account_id=opts.get("account_id"),
            request_id=opts.get("session_id"),
        )
        try:
            async with httpx.AsyncClient(timeout=_TIMEOUT) as http:
                response = await http.post(
                    _codex_responses_url(base_url), json=body, headers=headers
                )
        except httpx.RequestError as exc:
            raise BadRequestError(
                f"OpenAI account backend unreachable: {exc}", code="llm_unreachable"
            ) from exc
        if response.status_code >= 400:
            _raise(response)
        data = _response_payload(response)
        text = _response_text(data)
        usage = data.get("usage") or {}
        return LLMResult(
            text=text,
            model=str(data.get("model") or model),
            raw=data,
            tokens_in=usage.get("input_tokens"),
            tokens_out=usage.get("output_tokens"),
        )

    async def stream(self, prompt: Prompt, *, model: str, **opts: Any) -> AsyncIterator[LLMChunk]:
        result = await self.complete(prompt, model=model, **opts)
        if result.text:
            yield LLMChunk(delta=result.text)
        yield LLMChunk(delta="", done=True)

    async def healthcheck(
        self,
        *,
        api_key: str,
        base_url: str | None = None,
        account_id: str | None = None,
        session_token: str | None = None,
        model: str | None = None,
    ) -> ProviderStatus:
        _ = session_token
        if not api_key:
            return ProviderStatus(ok=False, detail="Missing OpenAI account access token.")
        try:
            async with httpx.AsyncClient(timeout=_HEALTH_TIMEOUT) as http:
                response = await http.post(
                    _codex_responses_url(base_url),
                    json=_body(
                        Prompt(messages=[{"role": "user", "content": "Reply exactly ok"}]),
                        model=model or _DEFAULT_MODEL,
                        stream=True,
                    ),
                    headers=_headers(api_key, account_id=account_id),
                )
        except httpx.RequestError as exc:
            return ProviderStatus(ok=False, detail=f"OpenAI account endpoint unreachable: {exc}")
        if response.status_code == 200:
            return ProviderStatus(ok=True, detail="OpenAI account token accepted.")
        if response.status_code in (401, 403):
            return ProviderStatus(
                ok=False,
                detail=f"OpenAI account token was rejected: {_error_detail(response)}",
            )
        return ProviderStatus(
            ok=False,
            detail=f"OpenAI account healthcheck returned status {response.status_code}: {_error_detail(response)}",
        )


def _conn(opts: dict[str, Any]) -> tuple[str, str]:
    access_token = opts.get("api_key")
    if not access_token:
        raise BadRequestError("Missing OpenAI account access token.", code="missing_secret")
    return access_token, (opts.get("base_url") or _CODEX_BASE_URL).rstrip("/")


def _headers(
    access_token: str,
    *,
    account_id: str | None = None,
    request_id: str | None = None,
) -> dict[str, str]:
    request_id = request_id or "jobpilot-openai-account"
    headers = {
        "Authorization": f"Bearer {access_token}",
        "OpenAI-Beta": "responses=experimental",
        "Content-Type": "application/json",
        "Accept": "text/event-stream",
        "originator": "openclaw",
        "User-Agent": "openclaw",
        "session_id": request_id,
        "x-client-request-id": request_id,
    }
    if account_id:
        headers["chatgpt-account-id"] = account_id
    return headers


def _codex_responses_url(base_url: str | None = None) -> str:
    url = (base_url or _CODEX_BASE_URL).rstrip("/")
    if url.endswith("/codex/responses"):
        return url
    if url.endswith("/codex"):
        return f"{url}/responses"
    if url.endswith("/backend-api"):
        return f"{url}/codex/responses"
    return f"{url}/responses"


def _body(prompt: Prompt, *, model: str, stream: bool) -> dict[str, Any]:
    return {
        "model": model,
        "store": False,
        "stream": stream,
        "instructions": prompt.system or "You are a helpful assistant.",
        "input": [
            {
                "role": msg["role"],
                "content": [{"type": "input_text", "text": str(msg["content"])}],
            }
            for msg in prompt.messages
        ],
        "text": {"verbosity": "low"},
        "include": ["reasoning.encrypted_content"],
        "tool_choice": "auto",
        "parallel_tool_calls": True,
    }


def _response_text(data: dict[str, Any]) -> str:
    if isinstance(data.get("output_text"), str):
        return data["output_text"]
    parts: list[str] = []
    for item in data.get("output") or []:
        if not isinstance(item, dict):
            continue
        for content in item.get("content") or []:
            if not isinstance(content, dict):
                continue
            if isinstance(content.get("text"), str):
                parts.append(content["text"])
            if isinstance(content.get("transcript"), str):
                parts.append(content["transcript"])
    return "".join(parts)


def _response_payload(response: httpx.Response) -> dict[str, Any]:
    try:
        payload = response.json()
    except ValueError:
        payload = _event_payload(response.text)
    return payload if isinstance(payload, dict) else {"output_text": str(payload)}


def _event_payload(text: str) -> dict[str, Any]:
    chunks: list[str] = []
    last_payload: dict[str, Any] = {}
    for line in text.splitlines():
        if not line.startswith("data:"):
            continue
        raw = line.removeprefix("data:").strip()
        if not raw or raw == "[DONE]":
            continue
        try:
            item = httpx.Response(200, content=raw).json()
        except ValueError:
            continue
        if isinstance(item, dict):
            last_payload = item
            delta = item.get("delta") or item.get("text")
            if not isinstance(delta, str):
                delta = _event_delta(item)
            if isinstance(delta, str):
                chunks.append(delta)
    if chunks:
        return {"output_text": "".join(chunks), **last_payload}
    return last_payload or {"output_text": text}


def _event_delta(item: dict[str, Any]) -> str | None:
    if item.get("type") in {
        "response.output_text.delta",
        "response.refusal.delta",
        "response.reasoning_summary_text.delta",
    }:
        value = item.get("delta")
        return value if isinstance(value, str) else None
    content = item.get("content")
    if isinstance(content, dict):
        text = content.get("text")
        return text if isinstance(text, str) else None
    return None


def _raise(response: httpx.Response) -> None:
    if response.status_code in (401, 403):
        raise BadRequestError(
            f"OpenAI account token was rejected: {_error_detail(response)}",
            code="llm_auth_failed",
        )
    raise BadRequestError(
        f"OpenAI account request failed with status {response.status_code}: {_error_detail(response)}",
        code="llm_request_failed",
    )


def _error_detail(response: httpx.Response) -> str:
    try:
        payload = response.json()
    except ValueError:
        return response.text[:240] or "empty response"
    error = payload.get("error")
    if isinstance(error, dict):
        return str(error.get("message") or error.get("code") or error)[:240]
    return str(payload.get("message") or payload)[:240]
