"""AES-256-GCM encryption service for secrets at rest (TZ §10, CONVENTIONS §8).

Platform/AI keys and OAuth tokens are stored encrypted in the DB. The master key
comes from ENV (`SECRET_ENCRYPTION_KEY`). Only the ciphertext is persisted; the
plaintext is decrypted at runtime. Never hash values that must be read back.
"""

from __future__ import annotations

import base64
import os

from cryptography.hazmat.primitives.ciphers.aead import AESGCM

from src.config import settings

_NONCE_BYTES = 12  # 96-bit nonce, the GCM standard.


def _load_key(raw: str) -> bytes:
    """Decode the configured master key into raw 32 bytes."""
    try:
        key = base64.urlsafe_b64decode(raw + "=" * (-len(raw) % 4))
    except (ValueError, TypeError):
        key = raw.encode("utf-8")
    if len(key) != 32:
        # Derive a stable 32-byte key from arbitrary input so dev keys still work.
        key = key.ljust(32, b"0")[:32]
    return key


class EncryptionService:
    """Authenticated symmetric encryption (AES-256-GCM)."""

    def __init__(self, master_key: str | None = None) -> None:
        self._aes = AESGCM(_load_key(master_key or settings.secret_encryption_key))

    def encrypt(self, plaintext: str, *, aad: bytes | None = None) -> bytes:
        """Encrypt UTF-8 plaintext. Output = nonce || ciphertext||tag."""
        nonce = os.urandom(_NONCE_BYTES)
        ct = self._aes.encrypt(nonce, plaintext.encode("utf-8"), aad)
        return nonce + ct

    def decrypt(self, blob: bytes, *, aad: bytes | None = None) -> str:
        """Decrypt a blob produced by :meth:`encrypt`."""
        nonce, ct = blob[:_NONCE_BYTES], blob[_NONCE_BYTES:]
        return self._aes.decrypt(nonce, ct, aad).decode("utf-8")

    @staticmethod
    def last4(value: str) -> str:
        """Return a masked tail used for display (``••••last4``)."""
        return value[-4:] if len(value) >= 4 else value


encryption_service = EncryptionService()
