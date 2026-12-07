from __future__ import annotations

import pytest
from cryptography.fernet import Fernet
from pydantic import ValidationError

from app.core.config import Settings


def _valid_kwargs() -> dict:
    return {
        "app_env": "development",
        "session_secret": "a-real-session-secret-value-123",
        "token_encryption_key": Fernet.generate_key().decode(),
        "_env_file": None,
    }


def test_settings_boot_with_valid_values() -> None:
    settings = Settings(**_valid_kwargs())
    assert settings.app_env == "development"
    assert settings.meta_configured is False
    assert settings.sync_database_url.startswith("sqlite://")


def test_missing_session_secret_fails_at_boot(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("SESSION_SECRET", raising=False)
    kwargs = _valid_kwargs()
    kwargs.pop("session_secret")
    with pytest.raises(ValidationError) as exc:
        Settings(**kwargs)
    assert "session_secret" in str(exc.value)


def test_short_session_secret_is_rejected() -> None:
    kwargs = _valid_kwargs()
    kwargs["session_secret"] = "short"
    with pytest.raises(ValidationError):
        Settings(**kwargs)


def test_placeholder_session_secret_is_rejected() -> None:
    kwargs = _valid_kwargs()
    kwargs["session_secret"] = "change-me-please-1234567"
    with pytest.raises(ValidationError):
        Settings(**kwargs)


def test_invalid_encryption_key_is_rejected() -> None:
    kwargs = _valid_kwargs()
    kwargs["token_encryption_key"] = "not-a-fernet-key"
    with pytest.raises(ValidationError) as exc:
        Settings(**kwargs)
    assert "TOKEN_ENCRYPTION_KEY" in str(exc.value)


def test_production_requires_meta_credentials() -> None:
    kwargs = _valid_kwargs()
    kwargs["app_env"] = "production"
    kwargs["database_url"] = "postgresql+asyncpg://u:p@db:5432/djmanny"
    kwargs["meta_redirect_uri"] = "https://app.example.com/callback"
    with pytest.raises(ValidationError) as exc:
        Settings(**kwargs)
    message = str(exc.value)
    assert "META_APP_ID" in message
    assert "META_WEBHOOK_VERIFY_TOKEN" in message


def test_production_rejects_sqlite() -> None:
    kwargs = _valid_kwargs()
    kwargs.update(
        app_env="production",
        meta_app_id="123",
        meta_app_secret="secret",
        meta_webhook_verify_token="verify",
        meta_redirect_uri="https://app.example.com/callback",
    )
    with pytest.raises(ValidationError) as exc:
        Settings(**kwargs)
    assert "PostgreSQL" in str(exc.value)


def test_send_delay_range_is_validated() -> None:
    kwargs = _valid_kwargs()
    kwargs.update(send_delay_min_ms=5000, send_delay_max_ms=1000)
    with pytest.raises(ValidationError):
        Settings(**kwargs)
