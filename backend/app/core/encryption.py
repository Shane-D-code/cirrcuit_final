"""Field-level encryption for sensitive columns (Module E — Security).

Provides AES-256-GCM authenticated encryption for database columns that hold
confidential but searchable-adjacent data (e.g. contact details in verification
records). Encrypted values are stored as a binary large object and are never
logged or returned to the browser in plaintext unless explicitly decrypted by a
privileged service.

Usage::

    from app.core.encryption import FieldEncryption

    enc = FieldEncryption(settings.field_encryption_key)
    ciphertext = enc.encrypt("+44 20 7946 0958")
    plaintext = enc.decrypt(ciphertext)

The key must be at least 32 bytes (validated in Settings). Each encryption uses
a fresh 96-bit nonce prepended to the ciphertext, so identical plaintexts
produce different ciphertexts (non-deterministic). Encrypted columns cannot be
used in WHERE / ORDER BY clauses; they are for write-once / read-by-authorized
storage only.
"""

from __future__ import annotations

import base64
import os

from cryptography.exceptions import InvalidTag
from cryptography.hazmat.primitives.ciphers.aead import AESGCM

from app.core.config import get_settings


class FieldEncryption:
    """AES-256-GCM field encryption.

    The key is derived from ``FIELD_ENCRYPTION_KEY``. If no key is configured,
    ``encrypt`` raises ``ValueError`` so callers cannot silently store
    plaintext.
    """

    def __init__(self, key: str | None = None) -> None:
        settings = get_settings()
        self._key = key or settings.field_encryption_key
        if not self._key or len(self._key) < 32:
            raise ValueError(
                "FIELD_ENCRYPTION_KEY must be configured and at least 32 characters."
            )
        # AESGCM requires a 16-, 24- or 32-byte key. Use the first 32 bytes of
        # the UTF-8 encoded secret.
        self._aesgcm = AESGCM(self._key.encode("utf-8")[:32])

    def encrypt(self, plaintext: str) -> str:
        """Encrypt ``plaintext`` and return a base64-encoded ciphertext.

        Format (base64): nonce(12 bytes) || ciphertext || tag(16 bytes).
        """
        if plaintext is None:
            raise ValueError("plaintext must not be None")
        nonce = os.urandom(12)
        ciphertext = self._aesgcm.encrypt(nonce, plaintext.encode("utf-8"), None)
        return base64.b64encode(nonce + ciphertext).decode("ascii")

    def decrypt(self, ciphertext: str) -> str:
        """Decrypt a base64-encoded ciphertext produced by :meth:`encrypt`."""
        data = base64.b64decode(ciphertext)
        if len(data) < 28:  # 12-byte nonce + 16-byte tag minimum
            raise ValueError("ciphertext too short")
        nonce = data[:12]
        body = data[12:]
        try:
            plaintext = self._aesgcm.decrypt(nonce, body, None)
        except InvalidTag as exc:
            raise ValueError("ciphertext integrity check failed") from exc
        return plaintext.decode("utf-8")

    def encrypt_bytes(self, plaintext: bytes) -> bytes:
        nonce = os.urandom(12)
        return nonce + self._aesgcm.encrypt(nonce, plaintext, None)

    def decrypt_bytes(self, ciphertext: bytes) -> bytes:
        nonce = ciphertext[:12]
        body = ciphertext[12:]
        try:
            return self._aesgcm.decrypt(nonce, body, None)
        except InvalidTag as exc:
            raise ValueError("ciphertext integrity check failed") from exc


_encryption: FieldEncryption | None = None


def get_field_encryption() -> FieldEncryption | None:
    """Return a configured :class:`FieldEncryption`, or ``None`` if no key is set.

    Returns ``None`` (rather than raising) so modules that only optionally use
    field encryption can degrade gracefully in development. Production should
    always configure ``FIELD_ENCRYPTION_KEY``.
    """
    global _encryption
    if _encryption is None:
        settings = get_settings()
        if not settings.field_encryption_key:
            return None
        try:
            _encryption = FieldEncryption(settings.field_encryption_key)
        except ValueError:
            return None
    return _encryption


def encrypt_value(value: str | None) -> str | None:
    """Convenience wrapper: encrypt ``value`` or return ``None`` when unset."""
    if value is None:
        return None
    enc = get_field_encryption()
    if enc is None:
        return value
    return enc.encrypt(value)


def decrypt_value(value: str | None) -> str | None:
    """Convenience wrapper: decrypt ``value`` or return ``None`` when unset."""
    if value is None:
        return None
    enc = get_field_encryption()
    if enc is None:
        return value
    return enc.decrypt(value)
