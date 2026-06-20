"""Chat assistant adapter - the LLM boundary (TZ §7.5, CONVENTIONS §4).

The only place the chat module touches the AI layer. It builds a provider-
agnostic ``Prompt`` from a conversation history plus a system prompt that frames
the assistant as a job-search helper, resolves the model via
``AiTask.CHAT_ASSISTANT`` routing, and calls the provider through the registry
abstraction - never an SDK directly.

Tests mock at this boundary (patch ``generate_reply``) so they never hit the
network, exactly as CONVENTIONS §5 requires.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING

from src.modules.ai.llm.base import Prompt
from src.modules.ai.llm.registry import get_provider
from src.modules.ai.llm.routing import AiTask, resolve_model

if TYPE_CHECKING:
    from collections.abc import Sequence

_SYSTEM = (
    "You are JobPilot, a helpful job-search assistant for a single candidate. "
    "Help the user search for roles, tailor their resume, draft cover letters, "
    "prepare for interviews and plan their applications. Be concise, practical "
    "and encouraging. Ground advice in what the user tells you and ask a "
    "clarifying question when a request is ambiguous. Reply with plain text only."
)


@dataclass(slots=True)
class HistoryTurn:
    """One prior turn fed to the model: a role and its text (TZ §7.5)."""

    role: str
    content: str


@dataclass(slots=True)
class AssistantReply:
    """The assistant's generated answer plus the model that produced it."""

    text: str
    model: str


async def generate_reply(
    *,
    history: Sequence[HistoryTurn],
    provider: str,
    api_key: str,
    base_url: str | None = None,
) -> AssistantReply:
    """Generate the assistant's next reply via the provider registry (DIP).

    Goes through ``LLMProvider.complete``. The concrete model is resolved from
    ``AiTask.CHAT_ASSISTANT`` routing so the conversation lands on a balanced
    model (TZ §24.3).
    """
    adapter = get_provider(provider)
    model = resolve_model(provider, AiTask.CHAT_ASSISTANT)
    messages = [{"role": turn.role, "content": turn.content} for turn in history]
    prompt = Prompt(system=_SYSTEM, messages=messages)
    result = await adapter.complete(prompt, model=model, api_key=api_key, base_url=base_url)
    return AssistantReply(text=result.text.strip(), model=result.model)
