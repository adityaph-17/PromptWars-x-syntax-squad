"""Flask application factory for Agent Trio."""

from __future__ import annotations

import os
from typing import Any

from dotenv import load_dotenv
from flask import Flask

from app.config import resolve_config_class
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

    if test_config:
        app.config.update(test_config)

    # Fail fast on missing/unsafe configuration
    config_cls.validate(app.config)

    configure_logging(app.logger, app.config["LOG_LEVEL"])

    # Initialize extensions
    db.init_app(app)
    migrate.init_app(app, db)
    csrf.init_app(app)

    # Ensure models are imported for Flask-Migrate metadata discovery
    from app import models  # noqa: F401
    from app.routes import api_v1_bp, web_bp

    app.register_blueprint(web_bp)
    app.register_blueprint(api_v1_bp)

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
