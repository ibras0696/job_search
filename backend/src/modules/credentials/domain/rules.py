"""Pure credentials business rules - no I/O (CONVENTIONS §1).

Answers *"what is valid?"*: which providers belong to which kind, and what the
secret field of a payload is (the value we mask + encrypt).
"""

from __future__ import annotations

from src.common.exceptions import BadRequestError
from src.modules.credentials.models import CredentialKind

# provider key -> the kind it belongs to (TZ §6 provider enum).
_PROVIDER_KIND: dict[str, CredentialKind] = {
    "hh": CredentialKind.SOURCE,
    # superjob is intentionally absent until a SuperJobConnector exists - allowing
    # the credential without a connector would let users "connect" a dead source.
    "openai": CredentialKind.LLM,
    "anthropic": CredentialKind.LLM,
    "deepseek": CredentialKind.LLM,
    "timeweb": CredentialKind.LLM,
    "custom": CredentialKind.LLM,
}

# The payload field holding the secret value (used for last4 + masking).
SECRET_FIELD = "api_key"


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
