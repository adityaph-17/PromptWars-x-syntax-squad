"""Environment-based application configuration and startup validation."""

from __future__ import annotations

import os
from datetime import timedelta
from typing import Any


PLACEHOLDER_SECRETS = {
    "",
    "replace-with-strong-random-secret",
    "changeme",
    "dev",
    "secret",
}


class ConfigurationError(RuntimeError):
    """Raised when required environment configuration is missing or unsafe."""


class BaseConfig:
    """Shared base configuration across all environments."""

    SECRET_KEY: str = ""
    SQLALCHEMY_DATABASE_URI: str = ""
    SQLALCHEMY_TRACK_MODIFICATIONS: bool = False
    SQLALCHEMY_ENGINE_OPTIONS: dict[str, Any] = {
        "pool_pre_ping": True,
    }

    # Security & Session Cookie Defaults
    SESSION_COOKIE_NAME: str = "agent_trio_session"
    SESSION_COOKIE_HTTPONLY: bool = True
    SESSION_COOKIE_SAMESITE: str = "Lax"
    SESSION_COOKIE_SECURE: bool = False
    PERMANENT_SESSION_LIFETIME: timedelta = timedelta(hours=8)
    WTF_CSRF_ENABLED: bool = True
    WTF_CSRF_TIME_LIMIT: int = 3600

    # Login Rate Limiting (requests per window)
    LOGIN_RATE_LIMIT_MAX_ATTEMPTS: int = 5
    LOGIN_RATE_LIMIT_WINDOW_SECONDS: int = 300

    # Logging
    LOG_LEVEL: str = "INFO"

    # AI Integration (Phase 3 — Groq)
    AI_PROVIDER: str = "groq"
    GROQ_API_KEY_1: str = ""
    GROQ_API_KEY_2: str = ""
    GROQ_API_KEY_3: str = ""
    GROQ_MODEL: str = "openai/gpt-oss-120b"
    GROQ_TIMEOUT: float = 60.0
    GROQ_MAX_RETRIES: int = 3
    GROQ_MAX_RETRY_WAIT: float = 25.0
    GROQ_MAX_COMPLETION_TOKENS: int = 4096
    GROQ_MAX_TOKENS_MASTERMIND: int = 2400
    GROQ_MAX_TOKENS_WORKHORSE: int = 4500
    GROQ_MAX_TOKENS_DEVILS_ADVOCATE: int = 2600

    @classmethod
    def validate(cls, config_mapping: dict[str, Any]) -> None:
        """Validate essential startup settings and fail fast on missing/unsafe values."""
        missing: list[str] = []

        secret_key = (config_mapping.get("SECRET_KEY") or "").strip()
        if not secret_key or secret_key in PLACEHOLDER_SECRETS:
            missing.append("SECRET_KEY (must be a strong, non-placeholder value)")

        db_uri = (config_mapping.get("SQLALCHEMY_DATABASE_URI") or "").strip()
        if not db_uri:
            missing.append("DATABASE_URL")

        if missing:
            raise ConfigurationError(
                "Invalid or missing required configuration: " + ", ".join(missing)
            )


class DevelopmentConfig(BaseConfig):
    """Local development configuration."""

    DEBUG: bool = True
    TESTING: bool = False
    SESSION_COOKIE_SECURE: bool = False


class TestingConfig(BaseConfig):
    """Isolated test configuration (never touches dev/prod DB)."""

    DEBUG: bool = False
    TESTING: bool = True
    SESSION_COOKIE_SECURE: bool = False
    WTF_CSRF_ENABLED: bool = True
    LOGIN_RATE_LIMIT_MAX_ATTEMPTS: int = 5
    LOGIN_RATE_LIMIT_WINDOW_SECONDS: int = 60


class ProductionConfig(BaseConfig):
    """Hardened production configuration."""

    DEBUG: bool = False
    TESTING: bool = False
    SESSION_COOKIE_SECURE: bool = True

    @classmethod
    def validate(cls, config_mapping: dict[str, Any]) -> None:
        super().validate(config_mapping)
        secret_key = (config_mapping.get("SECRET_KEY") or "").strip()
        if len(secret_key) < 32:
            raise ConfigurationError(
                "SECRET_KEY must be at least 32 characters long in production."
            )
        if not config_mapping.get("SESSION_COOKIE_SECURE", False):
            raise ConfigurationError(
                "SESSION_COOKIE_SECURE must be enabled in production."
            )


CONFIG_BY_ENV: dict[str, type[BaseConfig]] = {
    "development": DevelopmentConfig,
    "testing": TestingConfig,
    "production": ProductionConfig,
}


def normalize_database_url(raw_url: str) -> str:
    """Normalize PostgreSQL URLs to the psycopg3 SQLAlchemy dialect."""
    cleaned = (raw_url or "").strip()
    if cleaned.startswith("postgres://"):
        return "postgresql+psycopg://" + cleaned[len("postgres://") :]
    if cleaned.startswith("postgresql://"):
        return "postgresql+psycopg://" + cleaned[len("postgresql://") :]
    return cleaned


def resolve_config_class(env_name: str | None = None) -> type[BaseConfig]:
    """Resolve configuration class from FLASK_ENV, failing on unknown values."""
    resolved = (env_name or os.getenv("FLASK_ENV") or "development").strip().lower()
    if resolved not in CONFIG_BY_ENV:
        valid = ", ".join(sorted(CONFIG_BY_ENV))
        raise ConfigurationError(
            f"Unsupported FLASK_ENV '{resolved}'. Expected one of: {valid}."
        )
    return CONFIG_BY_ENV[resolved]
