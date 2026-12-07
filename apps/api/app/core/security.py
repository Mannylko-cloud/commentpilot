"""Password hashing and session token helpers.

Passwords are hashed with scrypt (stdlib `hashlib.scrypt`): memory-hard, no
extra dependency, and stored with its parameters so future tuning does not
invalidate existing hashes. Session tokens are opaque random strings; only a
SHA-256 digest of a token is ever stored, so a database leak does not hand out
live sessions.
"""

from __future__ import annotations

import base64
import hashlib
import hmac
import secrets

SCRYPT_N = 2**14  # CPU/memory cost (16 MiB)
SCRYPT_R = 8
SCRYPT_P = 1
SALT_BYTES = 16
KEY_BYTES = 32

PASSWORD_MIN_LENGTH = 10
PASSWORD_MAX_LENGTH = 200

_SCHEME = "scrypt"


def _b64(raw: bytes) -> str:
    return base64.b64encode(raw).decode("ascii")


def _unb64(value: str) -> bytes:
    return base64.b64decode(value.encode("ascii"), validate=True)


def hash_password(password: str) -> str:
    """Return `scrypt$n$r$p$salt$hash` for a plaintext password."""
    salt = secrets.token_bytes(SALT_BYTES)
    derived = hashlib.scrypt(
        password.encode("utf-8"),
        salt=salt,
        n=SCRYPT_N,
        r=SCRYPT_R,
        p=SCRYPT_P,
        dklen=KEY_BYTES,
    )
    return f"{_SCHEME}${SCRYPT_N}${SCRYPT_R}${SCRYPT_P}${_b64(salt)}${_b64(derived)}"


def verify_password(password: str, stored: str | None) -> bool:
    """Constant-time check. Returns False for malformed or missing hashes."""
    if not stored:
        return False
    try:
        scheme, n_raw, r_raw, p_raw, salt_raw, hash_raw = stored.split("$")
        if scheme != _SCHEME:
            return False
        derived = hashlib.scrypt(
            password.encode("utf-8"),
            salt=_unb64(salt_raw),
            n=int(n_raw),
            r=int(r_raw),
            p=int(p_raw),
            dklen=len(_unb64(hash_raw)),
        )
        return hmac.compare_digest(derived, _unb64(hash_raw))
    except (ValueError, TypeError, MemoryError):
        return False


# Verified against when the email is unknown, so a missing account takes the
# same time as a wrong password and cannot be detected by timing.
DUMMY_PASSWORD_HASH = hash_password("timing-equalizer-not-a-real-password")


def password_problem(password: str) -> str | None:
    """Human readable reason a password is unacceptable, or None."""
    if len(password) < PASSWORD_MIN_LENGTH:
        return f"Password kam se kam {PASSWORD_MIN_LENGTH} characters ka hona chahiye."
    if len(password) > PASSWORD_MAX_LENGTH:
        return f"Password {PASSWORD_MAX_LENGTH} characters se lamba nahi ho sakta."
    if password.strip() != password:
        return "Password ke shuru ya aakhir mein space nahi hona chahiye."
    return None


def new_session_token() -> str:
    """Opaque 256-bit session token. Only the digest is stored."""
    return secrets.token_urlsafe(32)


def hash_session_token(token: str) -> str:
    return hashlib.sha256(token.encode("utf-8")).hexdigest()
