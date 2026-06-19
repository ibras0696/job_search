"""OpenAI-compatible adapter (TZ §24.1).

Covers OpenAI, DeepSeek, Timeweb Cloud and local servers via ``base_url`` +
``api_key`` + ``model``. Stub for Sprint 0; implemented in Sprint 1.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

from src.modules.ai.llm.base import LLMChunk, LLMProvider, LLMResult, Prompt, ProviderStatus

if TYPE_CHECKING:
    from collections.abc import AsyncIterator


class OpenAICompatibleProvider(LLMProvider):
    """One adapter for every OpenAI-compatible API. Methods raise until Sprint 1."""

    name = "openai_compatible"

    async def complete(self, prompt: Prompt, *, model: str, **opts: Any) -> LLMResult:
        raise NotImplementedError("OpenAICompatibleProvider.complete — Sprint 1")

    async def stream(self, prompt: Prompt, *, model: str, **opts: Any) -> AsyncIterator[LLMChunk]:
        raise NotImplementedError("OpenAICompatibleProvider.stream — Sprint 1")
        yield LLMChunk(delta="")  # pragma: no cover — marks this an async generator

    async def healthcheck(self, *, api_key: str, base_url: str | None = None) -> ProviderStatus:
        raise NotImplementedError("OpenAICompatibleProvider.healthcheck — Sprint 1")
