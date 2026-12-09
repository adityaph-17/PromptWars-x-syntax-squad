"""Flask blueprints registration."""

from app.routes.api_v1 import api_events_bp, api_v1_bp
from app.routes.web import web_bp

__all__ = ["api_events_bp", "api_v1_bp", "web_bp"]
