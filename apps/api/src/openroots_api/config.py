"""Typed platform settings with startup validation.

Configuration layers (platform vs infrastructure vs org/project/module/user) are
described in ARCHITECTURE.md; this module covers platform + infrastructure settings
sourced from the environment. Organization, project, module, and user configuration
are database-backed (Phases 2-3).
"""

from __future__ import annotations

from enum import StrEnum
from functools import lru_cache

from pydantic import Field, SecretStr, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

_DEV_SECRET = "dev-insecure-secret-change-me"
_DEV_S3_SECRET = "openroots-dev-secret"


class Environment(StrEnum):
    DEVELOPMENT = "development"
    TEST = "test"
    PRODUCTION = "production"


class ConfigurationError(RuntimeError):
    """Raised at startup when settings are missing or unsafe. Message lists every
    problem at once so operators fix configuration in one pass."""


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_prefix="OPENROOTS_",
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    environment: Environment = Environment.DEVELOPMENT

    api_host: str = "0.0.0.0"
    api_port: int = Field(default=8000, ge=1, le=65535)

    # Secrets use SecretStr so they never appear in logs or reprs.
    secret_key: SecretStr = SecretStr(_DEV_SECRET)

    # Host-port defaults are deliberately non-standard (5433/6380/9100): the
    # standard ports on this host belong to the legacy Keyline Studio stack and
    # an unrelated host PostgreSQL that must never be touched.
    database_url: str = "postgresql+psycopg://openroots:openroots@localhost:5433/openroots"
    redis_url: str = "redis://localhost:6380/0"

    s3_endpoint_url: str = "http://localhost:9100"
    s3_access_key: str = "openroots"
    s3_secret_key: SecretStr = SecretStr(_DEV_S3_SECRET)
    s3_bucket: str = "openroots"

    log_level: str = "INFO"
    cors_origins: list[str] = ["http://localhost:5273"]

    # Module webhook ingestion (Slice B, B3): module_id -> HMAC secret. Sourced
    # from OPENROOTS_MODULE_WEBHOOK_SECRETS as a JSON object, e.g.
    # {"keyline-studio": "...", "agave-field": "..."}. Empty by default so no
    # webhook is accepted until an operator configures it.
    module_webhook_secrets: dict[str, str] = Field(default_factory=dict)

    @field_validator("log_level")
    @classmethod
    def _valid_log_level(cls, value: str) -> str:
        allowed = {"DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"}
        upper = value.upper()
        if upper not in allowed:
            raise ValueError(f"log_level must be one of {sorted(allowed)}, got {value!r}")
        return upper

    def problems(self) -> list[str]:
        """Environment-dependent safety checks, all reported together."""
        found: list[str] = []
        if self.environment is Environment.PRODUCTION:
            if self.secret_key.get_secret_value() == _DEV_SECRET:
                found.append("OPENROOTS_SECRET_KEY still has the insecure development default")
            if self.s3_secret_key.get_secret_value() == _DEV_S3_SECRET:
                found.append("OPENROOTS_S3_SECRET_KEY still has the insecure development default")
            if "openroots:openroots@" in self.database_url:
                found.append("OPENROOTS_DATABASE_URL uses the development credentials")
            if any(o == "*" for o in self.cors_origins):
                found.append("OPENROOTS_CORS_ORIGINS must not contain '*' in production")
        return found


def load_settings() -> Settings:
    """Build settings from the environment and fail fast with actionable messages."""
    try:
        settings = Settings()
    except Exception as exc:  # pydantic ValidationError → operator-readable message
        raise ConfigurationError(f"Invalid Open Roots configuration: {exc}") from exc
    if problems := settings.problems():
        raise ConfigurationError("Unsafe Open Roots configuration:\n- " + "\n- ".join(problems))
    return settings


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    return load_settings()
