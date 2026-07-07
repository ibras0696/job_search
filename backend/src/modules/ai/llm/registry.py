"""Provider registry: ``provider name -> adapter`` (TZ §24.1).

Adding a provider = one registration line. The factory resolves a credential's
``provider`` field to the right adapter at runtime (OCP/DIP).
"""

from __future__ import annotations

from typing import TYPE_CHECKING

from src.common.exceptions import BadRequestError
from src.modules.ai.llm.anthropic import AnthropicProvider
from src.modules.ai.llm.openai_codex import OpenAICodexProvider
from src.modules.ai.llm.openai_compatible import OpenAICompatibleProvider

if TYPE_CHECKING:
    from src.modules.ai.llm.base import LLMProvider

# provider key -> adapter instance. OpenAI-compatible covers OpenAI, DeepSeek,
# Timeweb Cloud and local servers via base_url (TZ §7.1).
_REGISTRY: dict[str, LLMProvider] = {
    "anthropic": AnthropicProvider(),
    "openai": OpenAICompatibleProvider(),
    "openai_codex": OpenAICodexProvider(),
    "deepseek": OpenAICompatibleProvider(),
    "timeweb": OpenAICompatibleProvider(),
    "custom": OpenAICompatibleProvider(),
}


def get_provider(provider: str) -> LLMProvider:
    """Resolve a provider key to its adapter, or raise a clear error."""
    adapter = _REGISTRY.get(provider)
    if adapter is None:
        raise BadRequestError(f"Unknown AI provider: {provider}", code="unknown_provider")
    return adapter
