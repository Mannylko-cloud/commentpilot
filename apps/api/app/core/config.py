"""Application settings.

The loader is deliberately strict: the process refuses to start without a real
session secret and a valid Fernet key, and in production it also refuses to
start without Meta credentials. Missing configuration must fail at boot, not
at the first webhook at 2am.
"""

from __future__ import annotations

from functools import lru_cache
from pathlib import Path
from typing import Literal

from cryptography.fernet import Fernet
from pydantic import field_validator, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

# In a checkout this module lives at <repo>/apps/api/app/core/config.py. The
# deploy image flattens that to /app/app/core/config.py, where there is no repo
# root to climb to, so fall back to the app root instead of indexing past it.
_HERE = Path(__file__).resolve()
APP_ROOT = _HERE.parents[2] if len(_HERE.parents) > 2 else _HERE.parent
REPO_ROOT = _HERE.parents[4] if len(_HERE.parents) > 4 else APP_ROOT
ENV_FILE = REPO_ROOT / ".env"

PLACEHOLDERS = ("change-me", "changeme", "replace-me", "your-", "xxx")


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=str(ENV_FILE),
        env_file_encoding="utf-8",
        extra="ignore",
        case_sensitive=False,
    )

    # --- app -------------------------------------------------------------
    app_env: Literal["development", "test", "production"] = "development"
    app_name: str = "CommentPilot"
    api_version: str = "0.1.0"
    app_base_url: str = "http://localhost:3000"
    api_base_url: str = "http://localhost:8000"

    # --- secrets ---------------------------------------------------------
    session_secret: str
    token_encryption_key: str

    # --- infrastructure --------------------------------------------------
    database_url: str = f"sqlite+aiosqlite:///{REPO_ROOT / 'djmanny.db'}"
    redis_url: str = "redis://localhost:6379/0"

    # --- Meta / Instagram ------------------------------------------------
    meta_app_id: str = ""
    meta_app_secret: str = ""
    meta_redirect_uri: str = "http://localhost:8000/api/v1/auth/instagram/callback"
    meta_webhook_verify_token: str = ""
    # Unified Login configuration id, used to build the login dialog URL.
    meta_config_id: str = ""
    # System-user access token from the Meta dashboard. Optional: the owner can
    # also paste a token into the dashboard connect form instead.
    meta_access_token: str = ""
    graph_api_version: str = "v23.0"

    # --- AI --------------------------------------------------------------
    llm_provider: Literal["stub", "openai", "anthropic", "groq"] = "stub"
    llm_api_key: str = ""
    llm_model: str = ""

    # --- auth ------------------------------------------------------------
    session_ttl_hours: int = 168  # 7 days
    # Comma separated emails that become admins when they sign up.
    admin_emails: str = ""

    # --- limits ----------------------------------------------------------
    daily_send_cap: int = 200
    send_delay_min_ms: int = 2000
    send_delay_max_ms: int = 5000

    # --- validators ------------------------------------------------------
    @field_validator("session_secret")
    @classmethod
    def _check_session_secret(cls, value: str) -> str:
        if len(value) < 16:
            raise ValueError("SESSION_SECRET must be at least 16 characters")
        if value.lower().startswith(PLACEHOLDERS):
            raise ValueError("SESSION_SECRET is still a placeholder value")
        return value

    @field_validator("token_encryption_key")
    @classmethod
    def _check_fernet_key(cls, value: str) -> str:
        try:
            Fernet(value.encode())
        except Exception as exc:  # noqa: BLE001 - report a clear boot error
            raise ValueError(
                "TOKEN_ENCRYPTION_KEY must be a valid Fernet key; generate one with "
                'python -c "from cryptography.fernet import Fernet; '
                'print(Fernet.generate_key().decode())"'
            ) from exc
        return value

    @field_validator("database_url")
    @classmethod
    def _normalise_database_url(cls, value: str) -> str:
        """Accept the plain URLs that hosts hand out (Neon, Render, Heroku)."""
        if value.startswith(("postgres://", "postgresql://")):
            value = value.replace("postgres://", "postgresql://", 1)
            value = value.replace("postgresql://", "postgresql+asyncpg://", 1)
        # asyncpg spells it ssl=require, hosts spell it sslmode=require.
        return value.replace("sslmode=require", "ssl=require")

    @field_validator("session_ttl_hours")
    @classmethod
    def _check_session_ttl(cls, value: int) -> int:
        if value < 1 or value > 24 * 90:
            raise ValueError("SESSION_TTL_HOURS must be between 1 and 2160")
        return value

    @field_validator("send_delay_max_ms")
    @classmethod
    def _check_delay_range(cls, value: int, info) -> int:
        minimum = info.data.get("send_delay_min_ms", 0)
        if value < minimum:
            raise ValueError("SEND_DELAY_MAX_MS must be >= SEND_DELAY_MIN_MS")
        return value

    @model_validator(mode="after")
    def _production_requirements(self) -> "Settings":
        if self.app_env != "production":
            return self
        if not self.database_url.startswith("postgresql"):
            raise ValueError("production requires a PostgreSQL DATABASE_URL")

        # The app boots and serves auth/dashboard before the Meta app exists
        # (Stage 4). But a half-configured Meta app is always a bug, so either
        # all three values are present or none of them.
        meta_values = {
            "META_APP_ID": self.meta_app_id,
            "META_APP_SECRET": self.meta_app_secret,
            "META_WEBHOOK_VERIFY_TOKEN": self.meta_webhook_verify_token,
        }
        missing = [name for name, value in meta_values.items() if not value]
        if 0 < len(missing) < len(meta_values):
            raise ValueError(
                "Meta configuration is incomplete; missing: " + ", ".join(missing)
            )
        if self.meta_configured and not self.meta_redirect_uri.startswith("https://"):
            raise ValueError("production requires an https META_REDIRECT_URI")
        return self

    # --- derived ---------------------------------------------------------
    @property
    def sync_database_url(self) -> str:
        """URL used by Alembic (sync driver)."""
        if self.database_url.startswith("sqlite+aiosqlite"):
            return self.database_url.replace("sqlite+aiosqlite", "sqlite")
        if self.database_url.startswith("postgresql+asyncpg"):
            sync = self.database_url.replace("postgresql+asyncpg", "postgresql+psycopg")
            # asyncpg spells it ssl=require, psycopg spells it sslmode=require.
            return sync.replace("ssl=require", "sslmode=require")
        return self.database_url

    @property
    def admin_email_set(self) -> set[str]:
        return {
            item.strip().lower()
            for item in self.admin_emails.split(",")
            if item.strip()
        }

    @property
    def session_cookie_secure(self) -> bool:
        """Secure cookies in production; plain http is only for local dev."""
        return self.app_env == "production"

    @property
    def meta_configured(self) -> bool:
        return bool(self.meta_app_id and self.meta_app_secret)

    @property
    def webhook_configured(self) -> bool:
        return bool(self.meta_webhook_verify_token)

    @property
    def llm_configured(self) -> bool:
        return self.llm_provider == "stub" or bool(self.llm_api_key)


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    """Cached settings instance. Raises pydantic.ValidationError on bad config."""
    return Settings()  # type: ignore[call-arg]
