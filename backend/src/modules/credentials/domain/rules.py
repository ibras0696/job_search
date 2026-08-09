"""Pure credentials business rules - no I/O (CONVENTIONS §1).

Answers *"what is valid?"*: which providers belong to which kind, and what the
secret field of a payload is (the value we mask + encrypt).
"""

from __future__ import annotations

from src.common.exceptions import BadRequestError
from src.modules.credentials.models import CredentialKind

# provider key -> the kind it belongs to (TZ §6 provider enum).
_PROVIDER_KIND: dict[str, CredentialKind] = {
    # Job sources that require stored credentials
    "hh":        CredentialKind.SOURCE,
    "hh_web":    CredentialKind.SOURCE,
    "superjob":  CredentialKind.SOURCE,
    "linkedin":  CredentialKind.SOURCE,
    # habr and remoteok use auth_type="none" — no credential stored; they are
    # always available directly through the connector without a secret.
    "openai":    CredentialKind.LLM,
    "anthropic": CredentialKind.LLM,
    "deepseek":  CredentialKind.LLM,
    "timeweb":   CredentialKind.LLM,
    "custom":    CredentialKind.LLM,
}

# The payload field holding the secret value (used for last4 + masking).
SECRET_FIELD = "api_key"
AUTH_API_KEY = "api_key"
AUTH_OPENAI_ACCOUNT = "openai_account"
# hh_web / superjob: a captured browser session (cookie jar) rather than an API
# key - see modules/hh_web/domain/curl_parser.py for how it's extracted from a
# pasted curl. Both cookie-session sources store their jar under "cookies_json".
AUTH_HH_COOKIE_SESSION = "hh_cookie_session"
AUTH_TYPES = {AUTH_API_KEY, AUTH_OPENAI_ACCOUNT, AUTH_HH_COOKIE_SESSION}
# Providers allowed to authenticate with a pasted cookie session.
_COOKIE_SESSION_PROVIDERS = {"hh_web", "superjob"}


def validate_provider(kind: CredentialKind, provider: str) -> None:
    """Reject a provider that is unknown or mismatched to its kind (TZ §6)."""
    expected = _PROVIDER_KIND.get(provider)
    if expected is None:
        raise BadRequestError(f"Unknown provider: {provider}", code="unknown_provider")
    if expected is not kind:
        raise BadRequestError(
            f"Provider {provider!r} is a {expected.value} credential, not {kind.value}.",
            code="provider_kind_mismatch",
        )


def extract_secret(payload: dict[str, str]) -> str:
    """Pull the secret value from a payload, or fail clearly (TZ §5.3)."""
    secret = payload.get(SECRET_FIELD)
    if not secret:
        raise BadRequestError(
            f"Payload must include a non-empty {SECRET_FIELD!r}.", code="missing_secret"
        )
    return secret


def validate_auth_type(provider: str, auth_type: str) -> None:
    """Validate how a provider authenticates.

    OpenAI supports both API keys and ChatGPT/Codex account tokens. Other
    providers stay API-key based unless a dedicated adapter is added.
    """
    if auth_type not in AUTH_TYPES:
        raise BadRequestError(
            f"Auth type must be one of {sorted(AUTH_TYPES)}.", code="auth_type_invalid"
        )
    if auth_type == AUTH_OPENAI_ACCOUNT and provider != "openai":
        raise BadRequestError(
            "OpenAI account auth is only supported for provider 'openai'.",
            code="auth_type_provider_mismatch",
        )
    if auth_type == AUTH_HH_COOKIE_SESSION and provider not in _COOKIE_SESSION_PROVIDERS:
        raise BadRequestError(
            "Cookie-session auth is only supported for providers "
            f"{sorted(_COOKIE_SESSION_PROVIDERS)}.",
            code="auth_type_provider_mismatch",
        )


# Timeweb Cloud AI is OpenAI-compatible and offers two connection styles (docs:
# ai-agents/api-usage). Both are Bearer-token; we build the right base_url so the
# shared OpenAI-compatible adapter works unchanged for either.
#   - agent   : per-agent endpoint, the base url embeds the agent UUID.
#   - gateway : direct AI Gateway, no agent UUID, the model is chosen per request.
_TIMEWEB_AGENT_BASE = "https://agent.timeweb.cloud/api/v1/cloud-ai/agents/{agent_id}/v1"
_TIMEWEB_GATEWAY_BASE = "https://api.timeweb.ai/v1"
_TIMEWEB_MODES = {"agent", "gateway"}


def normalize_meta(provider: str, meta: dict[str, str]) -> dict[str, str]:
    """Derive provider-specific connection meta (e.g. Timeweb base_url).

    Timeweb supports ``mode=agent`` (default; needs ``agent_id``) and
    ``mode=gateway`` (direct model access, no agent id, ``model`` chosen per
    request). The Bearer token is the secret; we only compute ``base_url`` here so
    the shared adapter is untouched. Other providers pass through.
    """
    if provider != "timeweb":
        return meta
    normalized = dict(meta)
    if normalized.get("base_url"):
        return normalized
    mode = normalized.get("mode") or "agent"
    if mode not in _TIMEWEB_MODES:
        raise BadRequestError(
            f"Timeweb mode must be one of {sorted(_TIMEWEB_MODES)}.",
            code="timeweb_mode_invalid",
        )
    normalized["mode"] = mode
    if mode == "gateway":
        normalized["base_url"] = _TIMEWEB_GATEWAY_BASE
        if not normalized.get("model"):
            raise BadRequestError(
                "Timeweb gateway mode requires a 'model' in meta (pick an available model).",
                code="timeweb_model_missing",
            )
        return normalized
    agent_id = normalized.get("agent_id")
    if not agent_id:
        raise BadRequestError(
            "Timeweb agent mode requires an 'agent_id' in meta (plus the Bearer token).",
            code="timeweb_agent_id_missing",
        )
    normalized["base_url"] = _TIMEWEB_AGENT_BASE.format(agent_id=agent_id)
    return normalized
