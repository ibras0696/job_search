"""OpenAI-compatible adapter (TZ §24.1, CONVENTIONS §4).

One adapter for every OpenAI-compatible API - OpenAI, DeepSeek, Timeweb Cloud and
local servers - selected by ``base_url`` + ``api_key`` + ``model``. The request
shape is finalised here; the real HTTP call lands in a later run (marked TODO).
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

from src.modules.ai.llm.base import LLMChunk, LLMResult, Prompt, ProviderStatus

if TYPE_CHECKING:
    from collections.abc import AsyncIterator

_DEFAULT_BASE_URL = "https://api.openai.com/v1"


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
        _ = self.build_chat_payload(prompt, model=model, **opts)
        # TODO(sprint-ai): POST {base_url}/chat/completions, take
        # choices[0].message.content into LLMResult, map usage tokens.
        raise NotImplementedError("OpenAICompatibleProvider.complete: real HTTP call pending")

    async def stream(self, prompt: Prompt, *, model: str, **opts: Any) -> AsyncIterator[LLMChunk]:
        _ = self.build_chat_payload(prompt, model=model, stream=True, **opts)
        # TODO(sprint-ai): SSE stream=true; yield choices[0].delta.content as
        # LLMChunk; terminate on the [DONE] sentinel with LLMChunk(done=True).
        raise NotImplementedError("OpenAICompatibleProvider.stream: real HTTP call pending")
        yield LLMChunk(delta="")  # pragma: no cover - marks this an async generator

    async def healthcheck(self, *, api_key: str, base_url: str | None = None) -> ProviderStatus:
        _ = (self.build_headers(api_key), base_url or _DEFAULT_BASE_URL)
        # TODO(sprint-ai): GET {base_url}/models; 200 → ok=True, 401 → ok=False.
        raise NotImplementedError("OpenAICompatibleProvider.healthcheck: real HTTP call pending")
