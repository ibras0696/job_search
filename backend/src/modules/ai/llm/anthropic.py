"""Anthropic (Claude) adapter - priority provider (TZ §24.1, CONVENTIONS §4).

Opus 4.8 for deep analysis, Haiku 4.5 for cheap bulk scoring. The request shape
is finalised here; the real HTTP call lands in a later run (marked TODO). One
adapter = one file (CONVENTIONS §2).
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

from src.modules.ai.llm.base import LLMChunk, LLMResult, Prompt, ProviderStatus

if TYPE_CHECKING:
    from collections.abc import AsyncIterator

_DEFAULT_BASE_URL = "https://api.anthropic.com"
_API_VERSION = "2023-06-01"
_DEFAULT_MAX_TOKENS = 4096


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
        _ = self.build_messages_payload(prompt, model=model, **opts)
        # TODO(sprint-ai): POST {base_url}/v1/messages with build_headers(api_key),
        # parse content[].text into LLMResult, map usage → tokens_in/out.
        raise NotImplementedError("AnthropicProvider.complete: real HTTP call pending")

    async def stream(self, prompt: Prompt, *, model: str, **opts: Any) -> AsyncIterator[LLMChunk]:
        _ = self.build_messages_payload(prompt, model=model, **opts)
        # TODO(sprint-ai): open the SSE stream (stream=true), yield content deltas
        # as LLMChunk, emit a final LLMChunk(done=True).
        raise NotImplementedError("AnthropicProvider.stream: real HTTP call pending")
        yield LLMChunk(delta="")  # pragma: no cover - marks this an async generator

    async def healthcheck(self, *, api_key: str, base_url: str | None = None) -> ProviderStatus:
        _ = (self.build_headers(api_key), base_url or _DEFAULT_BASE_URL)
        # TODO(sprint-ai): cheap models-list / 1-token ping; map auth errors → ok=False.
        raise NotImplementedError("AnthropicProvider.healthcheck: real HTTP call pending")
