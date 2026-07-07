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
    "Ты — JobPilot, персональный ассистент по поиску работы. "
    "Помогай пользователю искать вакансии, дорабатывать резюме, составлять "
    "сопроводительные письма, готовиться к собеседованиям и планировать отклики. "
    "Отвечай кратко и по делу, давай конкретные советы. "
    "Если запрос неоднозначен — уточни один вопрос. "
    "Отвечай только текстом, без markdown-разметки."
)

_RESUME_PREFIX = "\n\nКонтекст резюме кандидата:\n"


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
    model: str | None = None,
    account_id: str | None = None,
    session_token: str | None = None,
    resume_context: str | None = None,
) -> AssistantReply:
    """Generate the assistant's next reply via the provider registry (DIP).

    Goes through ``LLMProvider.complete``. The concrete model is resolved from
    ``AiTask.CHAT_ASSISTANT`` routing so the conversation lands on a balanced
    model (TZ §24.3). When ``resume_context`` is provided it is appended to the
    system prompt so the assistant can ground advice in the candidate's resume.
    """
    adapter = get_provider(provider)
    resolved_model = resolve_model(provider, AiTask.CHAT_ASSISTANT, override=model)
    messages = [{"role": turn.role, "content": turn.content} for turn in history]
    system = _SYSTEM + (_RESUME_PREFIX + resume_context if resume_context else "")
    prompt = Prompt(system=system, messages=messages)
    opts: dict = {"api_key": api_key, "base_url": base_url}
    if account_id:
        opts["account_id"] = account_id
    if session_token:
        opts["session_token"] = session_token
    result = await adapter.complete(prompt, model=resolved_model, **opts)
    return AssistantReply(text=result.text.strip(), model=result.model)
