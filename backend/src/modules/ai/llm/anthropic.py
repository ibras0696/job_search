"""Anthropic (Claude) adapter — priority provider (TZ §24.1).

Opus 4.8 for deep analysis, Haiku 4.5 for cheap bulk scoring. Stub for Sprint 0;
implemented in Sprint 1. One adapter = one file (CONVENTIONS §2).
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

from src.modules.ai.llm.base import LLMChunk, LLMProvider, LLMResult, Prompt, ProviderStatus

if TYPE_CHECKING:
    from collections.abc import AsyncIterator


class AnthropicProvider(LLMProvider):
    """Claude API adapter. Methods raise until implemented in Sprint 1."""

    name = "anthropic"

    async def complete(self, prompt: Prompt, *, model: str, **opts: Any) -> LLMResult:
        raise NotImplementedError("AnthropicProvider.complete — Sprint 1")

    async def stream(self, prompt: Prompt, *, model: str, **opts: Any) -> AsyncIterator[LLMChunk]:
        raise NotImplementedError("AnthropicProvider.stream — Sprint 1")
        yield LLMChunk(delta="")  # pragma: no cover — marks this an async generator

    async def healthcheck(self, *, api_key: str, base_url: str | None = None) -> ProviderStatus:
        raise NotImplementedError("AnthropicProvider.healthcheck — Sprint 1")
