"""Unified application entry point for development (`python3 run.py`) and WSGI (`gunicorn run:app`)."""

from __future__ import annotations

import os

from app import create_app

app = create_app()

if __name__ == "__main__":
    host = os.getenv("FLASK_HOST", "127.0.0.1")
    port = int(os.getenv("PORT", "5000"))
    debug = bool(app.config.get("DEBUG", False))
    app.run(host=host, port=port, debug=debug)
