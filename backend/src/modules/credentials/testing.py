"""Credential healthcheck bridge (TZ §5.3, §24.2).

Routes a credential to the right provider healthcheck. LLM credentials go
through the AI registry adapter; source connectors land here in a later run.
Until an adapter implements the real network call it raises
``NotImplementedError`` - we surface that as ``is_valid=false`` with a clear
reason rather than a 500 (CONVENTIONS: no silent failures).
"""

from __future__ import annotations

from src.modules.ai.llm.base import ProviderStatus
from src.modules.ai.llm.registry import get_provider
from src.modules.credentials.models import CredentialKind


async def test_credential(
    *, kind: CredentialKind, provider: str, api_key: str, base_url: str | None
) -> ProviderStatus:
    """Return the provider's health status for a stored credential."""
    if kind is CredentialKind.LLM:
        return await _test_llm(provider, api_key, base_url)
    # Source connectors (hh, superjob) are implemented in a later run (TZ §8).
    return ProviderStatus(ok=False, detail="Source connector test not yet available.")


async def _test_llm(provider: str, api_key: str, base_url: str | None) -> ProviderStatus:
    adapter = get_provider(provider)
    try:
        return await adapter.healthcheck(api_key=api_key, base_url=base_url)
    except NotImplementedError:
        return ProviderStatus(ok=False, detail="Provider healthcheck not yet implemented.")
