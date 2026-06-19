"""LLMProvider contract + shared DTOs (TZ §7.1, §24.1).

The minimal interface every AI provider implements. Services depend on this
Protocol, never on a concrete provider (DIP).
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import TYPE_CHECKING, Any, Protocol, runtime_checkable

if TYPE_CHECKING:
    from collections.abc import AsyncIterator


@dataclass(slots=True)
class Prompt:
    """A provider-agnostic prompt: system + ordered messages."""

    system: str | None = None
    messages: list[dict[str, str]] = field(default_factory=list)


@dataclass(slots=True)
class LLMResult:
    """Completed response from a provider."""

    text: str
    model: str
    raw: dict[str, Any] = field(default_factory=dict)
    tokens_in: int | None = None
    tokens_out: int | None = None


@dataclass(slots=True)
class LLMChunk:
    """A streamed delta of a response."""

    delta: str
    done: bool = False


@dataclass(slots=True)
class ProviderStatus:
    """Result of a healthcheck / `POST /credentials/{id}/test`."""

    ok: bool
    detail: str | None = None


@runtime_checkable
class LLMProvider(Protocol):
    """Pluggable AI provider contract."""

    name: str

    async def complete(self, prompt: Prompt, *, model: str, **opts: Any) -> LLMResult: ...

    async def stream(self, prompt: Prompt, *, model: str, **opts: Any) -> AsyncIterator[LLMChunk]: ...

    async def healthcheck(self, *, api_key: str, base_url: str | None = None) -> ProviderStatus: ...
