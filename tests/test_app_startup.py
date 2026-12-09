"""Tests for application factory startup, configuration validation, and DB health."""

from __future__ import annotations

import pytest

from app import create_app
from app.config import ConfigurationError, normalize_database_url
from app.logging_config import redact_sensitive_text


def test_app_startup_and_health_endpoint(client):
    response = client.get("/api/v1/health")
    assert response.status_code == 200
    payload = response.get_json()
    assert payload == {"data": {"status": "ok", "database": "connected"}}


def test_health_endpoint_handles_db_failure_gracefully(client, monkeypatch):
    monkeypatch.setattr(
        "app.routes.api_v1.check_database_health",
        lambda: False,
    )
    response = client.get("/api/v1/health")
    assert response.status_code == 503
    payload = response.get_json()
    assert payload == {"data": {"status": "degraded", "database": "unavailable"}}


def test_startup_rejects_missing_or_placeholder_secret_key():
    with pytest.raises(ConfigurationError, match="SECRET_KEY"):
        create_app(
            {
                "FLASK_ENV": "testing",
                "SECRET_KEY": "replace-with-strong-random-secret",
                "SQLALCHEMY_DATABASE_URI": "postgresql+psycopg://aditya@127.0.0.1:5432/agent_trio_test",
            }
        )


def test_startup_rejects_missing_database_url():
    with pytest.raises(ConfigurationError, match="DATABASE_URL"):
        create_app(
            {
                "FLASK_ENV": "testing",
                "SECRET_KEY": "a-valid-secret-key-for-testing-purposes-only",
                "SQLALCHEMY_DATABASE_URI": "",
            }
        )


def test_startup_rejects_short_production_secret():
    with pytest.raises(ConfigurationError, match="32 characters"):
        create_app(
            {
                "FLASK_ENV": "production",
                "SECRET_KEY": "too-short-secret",
                "SQLALCHEMY_DATABASE_URI": "postgresql+psycopg://aditya@127.0.0.1:5432/agent_trio_test",
            }
        )


def test_startup_rejects_unknown_flask_env():
    with pytest.raises(ConfigurationError, match="Unsupported FLASK_ENV"):
        create_app(
            {
                "FLASK_ENV": "staging_unknown",
                "SECRET_KEY": "test-suite-cryptographic-secret-key-at-least-32-chars",
                "SQLALCHEMY_DATABASE_URI": "postgresql+psycopg://aditya@127.0.0.1:5432/agent_trio_test",
            }
        )


def test_sensitive_log_redaction():
    raw = "Auth attempt failed password=MySecret123 token=abc.def.ghi"
    redacted = redact_sensitive_text(raw)
    assert "MySecret123" not in redacted
    assert "abc.def.ghi" not in redacted
    assert "password=[REDACTED]" in redacted
    assert "token=[REDACTED]" in redacted


def test_normalize_database_url_handles_cloud_schemes():
    assert (
        normalize_database_url("postgres://user:pass@host:5432/db")
        == "postgresql+psycopg://user:pass@host:5432/db"
    )
    assert (
        normalize_database_url("postgresql://user:pass@host:5432/db")
        == "postgresql+psycopg://user:pass@host:5432/db"
    )
    assert (
        normalize_database_url("postgresql+psycopg://user:pass@host:5432/db")
        == "postgresql+psycopg://user:pass@host:5432/db"
    )


def test_run_py_entrypoint_exports_app(monkeypatch):
    import importlib
    import os

    monkeypatch.setenv("FLASK_ENV", "testing")
    monkeypatch.setenv("SECRET_KEY", "test-suite-cryptographic-secret-key-at-least-32-chars")
    monkeypatch.setenv(
        "DATABASE_URL",
        os.getenv("TEST_DATABASE_URL", "postgresql+psycopg://aditya@127.0.0.1:5432/agent_trio_test"),
    )
    run_module = importlib.import_module("run")
    assert run_module.app is not None
    assert run_module.app.name == "app"
