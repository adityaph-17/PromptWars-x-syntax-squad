"""Pytest fixtures using an isolated PostgreSQL test database."""

from __future__ import annotations

import os
import re

import pytest
from flask_migrate import upgrade as alembic_upgrade
from sqlalchemy import text

from app import create_app
from app.extensions import db
from app.security.rate_limit import login_rate_limiter

DEFAULT_TEST_DB_URL = "postgresql+psycopg://aditya@127.0.0.1:5432/agent_trio_test"


def extract_csrf_token(html: str) -> str:
    """Extract hidden CSRF token from a rendered HTML form."""
    match = re.search(r'name="csrf_token"\s+value="([^"]+)"', html)
    if not match:
        raise AssertionError("CSRF token input not found in HTML response")
    return match.group(1)


@pytest.fixture(scope="session")
def app():
    """Create a Flask app configured for isolated PostgreSQL testing."""
    test_db_url = os.getenv("TEST_DATABASE_URL", DEFAULT_TEST_DB_URL)
    if "test" not in test_db_url.lower():
        raise RuntimeError(
            "Refusing to run test suite against non-test database URI."
        )

    flask_app = create_app(
        {
            "FLASK_ENV": "testing",
            "TESTING": True,
            "SECRET_KEY": "test-suite-cryptographic-secret-key-at-least-32-chars",
            "SQLALCHEMY_DATABASE_URI": test_db_url,
            "WTF_CSRF_ENABLED": True,
            "LOGIN_RATE_LIMIT_MAX_ATTEMPTS": 5,
            "LOGIN_RATE_LIMIT_WINDOW_SECONDS": 60,
        }
    )

    with flask_app.app_context():
        alembic_upgrade()
        db.session.remove()

    yield flask_app

    with flask_app.app_context():
        db.session.remove()
        db.engine.dispose()


@pytest.fixture(autouse=True)
def clean_state(app):
    """Reset database tables and rate limiter state before each test."""
    login_rate_limiter.reset_all()
    with app.app_context():
        db.session.remove()
        db.session.execute(text("TRUNCATE TABLE users CASCADE;"))
        db.session.commit()
    yield
    with app.app_context():
        db.session.rollback()
        db.session.remove()


@pytest.fixture()
def client(app):
    """Flask test client with isolated cookie jar."""
    return app.test_client()


@pytest.fixture()
def csrf_client(client):
    """Fetch a fresh CSRF token bound to the client's current session."""

    def _get_token() -> str:
        resp = client.get("/api/v1/auth/csrf")
        assert resp.status_code == 200
        return resp.get_json()["data"]["csrf_token"]

    return _get_token
