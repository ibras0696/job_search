"""Auth primitives: Argon2 password hashing + JWT encode/decode (TZ §5.1, §10).

Technical helpers (no business rules, no DB). Passwords use Argon2 (irreversible).
Access/refresh tokens are signed JWTs; ``typ`` distinguishes them.
"""

from __future__ import annotations

import uuid
from datetime import UTC, datetime, timedelta
from typing import Any

import jwt
from argon2 import PasswordHasher
from argon2.exceptions import VerifyMismatchError

from src.common.exceptions import UnauthorizedError
from src.config import settings

_hasher = PasswordHasher()
_ALGORITHM = "HS256"

TOKEN_ACCESS = "access"  # token *type* label, not a secret
TOKEN_REFRESH = "refresh"


def hash_password(password: str) -> str:
    """Hash a plaintext password with Argon2."""
    return _hasher.hash(password)


def verify_password(password: str, password_hash: str) -> bool:
    """Verify a plaintext password against an Argon2 hash."""
    try:
        return _hasher.verify(password_hash, password)
    except VerifyMismatchError:
        return False


def _encode(payload: dict[str, Any], ttl_seconds: int, token_type: str) -> str:
    now = datetime.now(UTC)
    body = {
        **payload,
        "typ": token_type,
        "iat": now,
        "exp": now + timedelta(seconds=ttl_seconds),
        "jti": uuid.uuid4().hex,
    }
    return jwt.encode(body, settings.jwt_secret, algorithm=_ALGORITHM)


def make_access_token(*, user_id: str, role: str) -> str:
    """Sign a short-lived access token carrying identity + role (TZ §5.1)."""
    return _encode({"sub": user_id, "role": role}, settings.jwt_access_ttl, TOKEN_ACCESS)


def make_refresh_token(*, user_id: str, ttl_seconds: int) -> str:
    """Sign a refresh token; TTL is chosen by the remember-me rule (TZ §5.1)."""
    return _encode({"sub": user_id}, ttl_seconds, TOKEN_REFRESH)


def decode_token(token: str, *, expected_type: str) -> dict[str, Any]:
    """Decode + verify a JWT, asserting its ``typ``. Raises on any failure."""
    try:
        claims = jwt.decode(token, settings.jwt_secret, algorithms=[_ALGORITHM])
    except jwt.ExpiredSignatureError as exc:
        raise UnauthorizedError("Token has expired.", code="token_expired") from exc
    except jwt.InvalidTokenError as exc:
        raise UnauthorizedError("Invalid token.", code="invalid_token") from exc
    if claims.get("typ") != expected_type:
        raise UnauthorizedError("Wrong token type.", code="invalid_token")
    return claims
