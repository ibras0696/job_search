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
from src.modules.sources.connectors.registry import get_connector


async def test_credential(
    *,
    kind: CredentialKind,
    provider: str,
    api_key: str,
    base_url: str | None,
    account_id: str | None,
    session_token: str | None,
    model: str | None,
) -> ProviderStatus:
    """Return the provider's health status for a stored credential."""
    if kind is CredentialKind.LLM:
        return await _test_llm(
            provider,
            api_key,
            base_url,
            account_id=account_id,
            session_token=session_token,
            model=model,
        )
    return await _test_source(provider, api_key)


async def _test_llm(
    provider: str,
    api_key: str,
    base_url: str | None,
    *,
    account_id: str | None = None,
    session_token: str | None = None,
    model: str | None = None,
) -> ProviderStatus:
    adapter = get_provider(provider)
    try:
        if provider == "openai_codex":
            return await adapter.healthcheck(
                api_key=api_key,
                base_url=base_url,
                account_id=account_id,
                session_token=session_token,
                model=model,
            )
        return await adapter.healthcheck(api_key=api_key, base_url=base_url)
    except NotImplementedError:
        return ProviderStatus(ok=False, detail="Provider healthcheck not yet implemented.")


async def _test_source(provider: str, api_key: str) -> ProviderStatus:
    connector = get_connector(provider)
    healthcheck = getattr(connector, "healthcheck", None)
    if healthcheck is None:
        return ProviderStatus(ok=False, detail="Source connector test not implemented.")
    try:
        ok, detail = await healthcheck(api_key=api_key)
        return ProviderStatus(ok=ok, detail=detail)
    except NotImplementedError:
        return ProviderStatus(ok=False, detail="Source connector test not implemented.")
