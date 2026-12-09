"""Flask application factory for Agent Trio."""

from __future__ import annotations

import os
from typing import Any

from dotenv import load_dotenv
from flask import Flask
from werkzeug.middleware.proxy_fix import ProxyFix

from app.config import normalize_database_url, resolve_config_class
from app.errors import register_error_handlers
from app.extensions import csrf, db, migrate
from app.logging_config import configure_logging
from app.security.decorators import load_current_user


def create_app(test_config: dict[str, Any] | None = None) -> Flask:
    """Create, configure, and validate the Flask application instance."""
    if test_config is None:
        load_dotenv()

    env_override = test_config.get("FLASK_ENV") if test_config else None
    config_cls = resolve_config_class(env_override)

    app = Flask(
        __name__,
        template_folder="templates",
        static_folder="static",
    )
    app.config.from_object(config_cls)

    # Populate runtime values from environment variables before test overrides
    if not app.config.get("SECRET_KEY"):
        app.config["SECRET_KEY"] = os.getenv("SECRET_KEY", "")
    if not app.config.get("SQLALCHEMY_DATABASE_URI"):
        app.config["SQLALCHEMY_DATABASE_URI"] = os.getenv("DATABASE_URL", "")
    app.config["LOG_LEVEL"] = os.getenv("LOG_LEVEL", app.config.get("LOG_LEVEL", "INFO"))

    # Populate AI settings from environment before test overrides
    app.config["AI_PROVIDER"] = (
        os.getenv("AI_PROVIDER", app.config.get("AI_PROVIDER", "groq")).strip().lower()
        or "groq"
    )
    app.config["GROQ_API_KEY_1"] = os.getenv("GROQ_API_KEY_1", app.config.get("GROQ_API_KEY_1", "")).strip()
    app.config["GROQ_API_KEY_2"] = os.getenv("GROQ_API_KEY_2", app.config.get("GROQ_API_KEY_2", "")).strip()
    app.config["GROQ_API_KEY_3"] = os.getenv("GROQ_API_KEY_3", app.config.get("GROQ_API_KEY_3", "")).strip()
    app.config["GROQ_MODEL"] = os.getenv("GROQ_MODEL", app.config.get("GROQ_MODEL", "openai/gpt-oss-120b")).strip() or "openai/gpt-oss-120b"
    try:
        raw_timeout = float(os.getenv("GROQ_TIMEOUT", str(app.config.get("GROQ_TIMEOUT", 60.0))))
        app.config["GROQ_TIMEOUT"] = max(5.0, min(120.0, raw_timeout))
    except ValueError:
        app.config["GROQ_TIMEOUT"] = 60.0
    try:
        raw_retries = int(os.getenv("GROQ_MAX_RETRIES", str(app.config.get("GROQ_MAX_RETRIES", 3))))
        app.config["GROQ_MAX_RETRIES"] = max(0, min(5, raw_retries))
    except ValueError:
        app.config["GROQ_MAX_RETRIES"] = 3
    try:
        raw_max_wait = float(os.getenv("GROQ_MAX_RETRY_WAIT", str(app.config.get("GROQ_MAX_RETRY_WAIT", 25.0))))
        app.config["GROQ_MAX_RETRY_WAIT"] = max(1.0, min(60.0, raw_max_wait))
    except ValueError:
        app.config["GROQ_MAX_RETRY_WAIT"] = 25.0
    try:
        raw_max_tokens = int(os.getenv("GROQ_MAX_COMPLETION_TOKENS", str(app.config.get("GROQ_MAX_COMPLETION_TOKENS", 4096))))
        app.config["GROQ_MAX_COMPLETION_TOKENS"] = max(1024, min(8192, raw_max_tokens))
    except ValueError:
        app.config["GROQ_MAX_COMPLETION_TOKENS"] = 4096

    for env_key, default_val, low_bound in (
        ("GROQ_MAX_TOKENS_MASTERMIND", 2400, 1024),
        ("GROQ_MAX_TOKENS_WORKHORSE", 4500, 3000),
        ("GROQ_MAX_TOKENS_DEVILS_ADVOCATE", 2600, 1024),
    ):
        try:
            raw_val = os.getenv(env_key)
            parsed = int(raw_val) if raw_val not in (None, "") else default_val
            app.config[env_key] = max(low_bound, min(8192, parsed))
        except ValueError:
            app.config[env_key] = default_val

    if test_config:
        app.config.update(test_config)

    app.config["SQLALCHEMY_DATABASE_URI"] = normalize_database_url(
        app.config.get("SQLALCHEMY_DATABASE_URI", "")
    )

    # Fail fast on missing/unsafe configuration
    config_cls.validate(app.config)

    if not app.debug and not app.testing:
        app.wsgi_app = ProxyFix(app.wsgi_app, x_for=1, x_proto=1, x_host=1, x_port=1)

    configure_logging(app.logger, app.config["LOG_LEVEL"])

    # Initialize extensions
    db.init_app(app)
    migrate.init_app(app, db)
    csrf.init_app(app)

    # Ensure models are imported for Flask-Migrate metadata discovery
    from app import models  # noqa: F401
    from app.routes import api_events_bp, api_v1_bp, web_bp

    app.register_blueprint(web_bp)
    app.register_blueprint(api_v1_bp)
    app.register_blueprint(api_events_bp)

    register_error_handlers(app)

    @app.context_processor
    def inject_user_context() -> dict[str, Any]:
        return {"current_user": load_current_user()}

    @app.after_request
    def apply_security_headers(response):
        response.headers.setdefault("X-Content-Type-Options", "nosniff")
        response.headers.setdefault("X-Frame-Options", "DENY")
        response.headers.setdefault("Referrer-Policy", "strict-origin-when-cross-origin")
        return response

    app.logger.info(
        "Agent Trio Flask application initialized env=%s",
        env_override or os.getenv("FLASK_ENV", "development"),
    )
    return app
