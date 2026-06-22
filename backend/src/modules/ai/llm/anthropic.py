"""Anthropic (Claude) adapter - priority provider (TZ §24.1, CONVENTIONS §4).

Opus 4.8 for deep analysis, Haiku 4.5 for cheap bulk scoring. The connection
secret (``api_key``) and optional ``base_url`` arrive via ``**opts`` from the
calling boundary. One adapter = one file (CONVENTIONS §2).
"""

from __future__ import annotations

import json
from typing import TYPE_CHECKING, Any

import httpx

from src.common.exceptions import BadRequestError
from src.modules.ai.llm.base import LLMChunk, LLMResult, Prompt, ProviderStatus

if TYPE_CHECKING:
    from collections.abc import AsyncIterator

_DEFAULT_BASE_URL = "https://api.anthropic.com"
_API_VERSION = "2023-06-01"
_DEFAULT_MAX_TOKENS = 4096
_COMPLETE_TIMEOUT = 60.0
_HEALTH_TIMEOUT = 10.0


class AnthropicProvider:
    """Claude API adapter implementing the ``LLMProvider`` protocol."""

    name = "anthropic"

    @staticmethod
    def build_messages_payload(prompt: Prompt, *, model: str, **opts: Any) -> dict[str, Any]:
        """Map a provider-agnostic ``Prompt`` to the Anthropic Messages body.

        Anthropic takes ``system`` as a top-level field, separate from messages.
        """
        body: dict[str, Any] = {
            "model": model,
            "messages": prompt.messages,
            "max_tokens": opts.get("max_tokens", _DEFAULT_MAX_TOKENS),
        }
        if prompt.system:
            body["system"] = prompt.system
        if "temperature" in opts:
            body["temperature"] = opts["temperature"]
        return body

    @staticmethod
    def build_headers(api_key: str) -> dict[str, str]:
        """Authentication + version headers for the Anthropic API."""
        return {
            "x-api-key": api_key,
            "anthropic-version": _API_VERSION,
            "content-type": "application/json",
        }

    async def complete(self, prompt: Prompt, *, model: str, **opts: Any) -> LLMResult:
        api_key, base_url = _conn(opts)
        body = self.build_messages_payload(prompt, model=model, **opts)
        try:
            async with httpx.AsyncClient(timeout=_COMPLETE_TIMEOUT) as http:
                response = await http.post(
                    f"{base_url}/v1/messages", json=body, headers=self.build_headers(api_key)
                )
        except httpx.RequestError as exc:
            raise BadRequestError(
                f"LLM provider unreachable: {exc}", code="llm_unreachable"
            ) from exc
        data = _parse(response)
        text = "".join(
            block.get("text", "")
            for block in (data.get("content") or [])
            if isinstance(block, dict) and block.get("type") == "text"
        )
        usage = data.get("usage") or {}
        return LLMResult(
            text=text,
            model=str(data.get("model") or model),
            raw=data,
            tokens_in=usage.get("input_tokens"),
            tokens_out=usage.get("output_tokens"),
        )

    async def stream(self, prompt: Prompt, *, model: str, **opts: Any) -> AsyncIterator[LLMChunk]:
        api_key, base_url = _conn(opts)
        body = self.build_messages_payload(prompt, model=model, **opts)
        body["stream"] = True
        try:
            async with (
                httpx.AsyncClient(timeout=_COMPLETE_TIMEOUT) as http,
                http.stream(
                    "POST", f"{base_url}/v1/messages", json=body, headers=self.build_headers(api_key)
                ) as response,
            ):
                if response.status_code >= 400:
                    await response.aread()
                    _parse(response)
                async for line in response.aiter_lines():
                    if not line.startswith("data:"):
                        continue
                    delta = _delta_from(line[len("data:"):].strip())
                    if delta:
                        yield LLMChunk(delta=delta)
                yield LLMChunk(delta="", done=True)
        except httpx.RequestError as exc:
            raise BadRequestError(
                f"LLM provider unreachable: {exc}", code="llm_unreachable"
            ) from exc

    async def healthcheck(self, *, api_key: str, base_url: str | None = None) -> ProviderStatus:
        url = (base_url or _DEFAULT_BASE_URL).rstrip("/")
        try:
            async with httpx.AsyncClient(timeout=_HEALTH_TIMEOUT) as http:
                response = await http.get(f"{url}/v1/models", headers=self.build_headers(api_key))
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
    return api_key, (opts.get("base_url") or _DEFAULT_BASE_URL).rstrip("/")


def _delta_from(payload: str) -> str:
    """Extract incremental text from one Anthropic SSE event line."""
    try:
        event = json.loads(payload)
    except json.JSONDecodeError:
        return ""
    if event.get("type") == "content_block_delta":
        return (event.get("delta") or {}).get("text") or ""
    return ""


def _parse(response: httpx.Response) -> dict[str, Any]:
    """Raise a typed error on a non-2xx Anthropic response, else return the JSON body."""
    if response.status_code in (401, 403):
        raise BadRequestError("Provider rejected the API key.", code="llm_auth_failed")
    if response.status_code >= 400:
        raise BadRequestError(
            f"LLM request failed with status {response.status_code}.", code="llm_request_failed"
        )
    return response.json()
