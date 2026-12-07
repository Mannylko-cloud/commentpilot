"""Token encryption.

Instagram access tokens are encrypted with Fernet (AES-128-CBC + HMAC) before
they touch the database. Nothing else in the codebase may read or write the
token columns directly.
"""

from __future__ import annotations

from cryptography.fernet import Fernet, InvalidToken

from app.core.config import Settings, get_settings


class TokenCipher:
    def __init__(self, key: str) -> None:
        self._fernet = Fernet(key.encode())

    def encrypt(self, plaintext: str) -> bytes:
        if not plaintext:
            raise ValueError("cannot encrypt an empty token")
        return self._fernet.encrypt(plaintext.encode("utf-8"))

    def decrypt(self, ciphertext: bytes) -> str:
        try:
            return self._fernet.decrypt(ciphertext).decode("utf-8")
        except InvalidToken as exc:
            raise ValueError(
                "token could not be decrypted; the encryption key may have changed"
            ) from exc


def get_cipher(settings: Settings | None = None) -> TokenCipher:
    return TokenCipher((settings or get_settings()).token_encryption_key)
