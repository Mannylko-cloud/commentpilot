from __future__ import annotations

import pytest
from cryptography.fernet import Fernet

from app.core.crypto import TokenCipher


def test_encrypt_decrypt_roundtrip() -> None:
    cipher = TokenCipher(Fernet.generate_key().decode())
    token = "IGQVJYexampletokenvalue123"
    ciphertext = cipher.encrypt(token)

    assert ciphertext != token.encode()
    assert token.encode() not in ciphertext
    assert cipher.decrypt(ciphertext) == token


def test_ciphertext_differs_each_time() -> None:
    cipher = TokenCipher(Fernet.generate_key().decode())
    first = cipher.encrypt("same-token")
    second = cipher.encrypt("same-token")
    assert first != second  # Fernet includes a random IV
    assert cipher.decrypt(first) == cipher.decrypt(second) == "same-token"


def test_wrong_key_cannot_decrypt() -> None:
    cipher_a = TokenCipher(Fernet.generate_key().decode())
    cipher_b = TokenCipher(Fernet.generate_key().decode())
    ciphertext = cipher_a.encrypt("secret-token")
    with pytest.raises(ValueError):
        cipher_b.decrypt(ciphertext)


def test_empty_token_is_rejected() -> None:
    cipher = TokenCipher(Fernet.generate_key().decode())
    with pytest.raises(ValueError):
        cipher.encrypt("")
