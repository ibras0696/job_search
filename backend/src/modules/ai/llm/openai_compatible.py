"""OpenAI-compatible adapter (TZ §24.1, CONVENTIONS §4).

One adapter for every OpenAI-compatible API - OpenAI, DeepSeek, Timeweb Cloud and
local servers - selected by ``base_url`` + ``api_key`` + ``model``. The connection
secret (``api_key``) and optional ``base_url`` arrive via ``**opts`` from the
calling boundary (cover_letter / analyzer / chat), never from an SDK global.
"""

from __future__ import annotations

import json
from typing import TYPE_CHECKING, Any

import httpx

from src.common.exceptions import BadRequestError
from src.modules.ai.llm.base import LLMChunk, LLMResult, Prompt, ProviderStatus

if TYPE_CHECKING:
    from collections.abc import AsyncIterator

_DEFAULT_BASE_URL = "https://api.openai.com/v1"
_COMPLETE_TIMEOUT = 60.0
_HEALTH_TIMEOUT = 10.0


class OpenAICompatibleProvider:
    """Adapter for any OpenAI Chat Completions-compatible endpoint."""

    name = "openai_compatible"

    @staticmethod
    def build_chat_payload(prompt: Prompt, *, model: str, **opts: Any) -> dict[str, Any]:
        """Map a provider-agnostic ``Prompt`` to a Chat Completions body.

        The system prompt becomes a leading ``system`` message (OpenAI style).
        """
        messages: list[dict[str, str]] = []
        if prompt.system:
            messages.append({"role": "system", "content": prompt.system})
        messages.extend(prompt.messages)
        body: dict[str, Any] = {"model": model, "messages": messages}
        if "temperature" in opts:
            body["temperature"] = opts["temperature"]
        if "max_tokens" in opts:
            body["max_tokens"] = opts["max_tokens"]
        return body

    @staticmethod
    def build_headers(api_key: str) -> dict[str, str]:
        """Bearer authentication header for OpenAI-compatible APIs."""
        return {"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"}

    async def complete(self, prompt: Prompt, *, model: str, **opts: Any) -> LLMResult:
        api_key, base_url = _conn(opts)
        body = self.build_chat_payload(prompt, model=model, **opts)
        try:
            async with httpx.AsyncClient(timeout=_COMPLETE_TIMEOUT) as http:
                response = await http.post(
                    f"{base_url}/chat/completions", json=body, headers=self.build_headers(api_key)
                )
        except httpx.RequestError as exc:
            raise BadRequestError(
                f"LLM provider unreachable: {exc}", code="llm_unreachable"
            ) from exc
        data = _parse(response)
        choice = (data.get("choices") or [{}])[0]
        text = (choice.get("message") or {}).get("content") or ""
        usage = data.get("usage") or {}
        return LLMResult(
            text=text,
            model=str(data.get("model") or model),
            raw=data,
            tokens_in=usage.get("prompt_tokens"),
            tokens_out=usage.get("completion_tokens"),
        )

    async def stream(self, prompt: Prompt, *, model: str, **opts: Any) -> AsyncIterator[LLMChunk]:
        api_key, base_url = _conn(opts)
        body = self.build_chat_payload(prompt, model=model, **opts)
        body["stream"] = True
        try:
            async with (
                httpx.AsyncClient(timeout=_COMPLETE_TIMEOUT) as http,
                http.stream(
                    "POST", f"{base_url}/chat/completions", json=body, headers=self.build_headers(api_key)
                ) as response,
            ):
                if response.status_code >= 400:
                    await response.aread()
                    _parse(response)
                async for line in response.aiter_lines():
                    if not line.startswith("data:"):
                        continue
                    payload = line[len("data:"):].strip()
                    if payload == "[DONE]":
                        yield LLMChunk(delta="", done=True)
                        return
                    delta = _delta_from(payload)
                    if delta:
                        yield LLMChunk(delta=delta)
        except httpx.RequestError as exc:
            raise BadRequestError(
                f"LLM provider unreachable: {exc}", code="llm_unreachable"
            ) from exc

    async def healthcheck(self, *, api_key: str, base_url: str | None = None) -> ProviderStatus:
        url = _normalize_base(base_url)
        try:
            async with httpx.AsyncClient(timeout=_HEALTH_TIMEOUT) as http:
                response = await http.get(f"{url}/models", headers=self.build_headers(api_key))
        except httpx.RequestError as exc:
            return ProviderStatus(ok=False, detail=f"Endpoint unreachable: {exc}")
        if response.status_code == 200:
            return ProviderStatus(ok=True, detail="Key accepted.")
        if response.status_code in (401, 403):
            return ProviderStatus(ok=False, detail="Provider rejected the API key.")
        return ProviderStatus(ok=False, detail=f"Provider returned status {response.status_code}.")


def _conn(opts: dict[str, Any]) -> tuple[str, str]:
    """Pull the required api_key + normalised base_url out of the call opts."""
    api_key = opts.get("api_key")
    if not api_key:
        raise BadRequestError("Missing api_key for the LLM call.", code="missing_secret")
    return api_key, _normalize_base(opts.get("base_url"))


def _normalize_base(base_url: str | None) -> str:
    return (base_url or _DEFAULT_BASE_URL).rstrip("/")


def _delta_from(payload: str) -> str:
    """Extract the incremental content from one SSE chat.completion chunk."""
    try:
        chunk = json.loads(payload)
    except json.JSONDecodeError:
        return ""
    choice = (chunk.get("choices") or [{}])[0]
    return (choice.get("delta") or {}).get("content") or ""


def _parse(response: httpx.Response) -> dict[str, Any]:
    """Raise a typed error on a non-2xx LLM response, else return the JSON body."""
    if response.status_code in (401, 403):
        raise BadRequestError("Provider rejected the API key.", code="llm_auth_failed")
    if response.status_code >= 400:
        raise BadRequestError(
            f"LLM request failed with status {response.status_code}.", code="llm_request_failed"
        )
    return response.json()
