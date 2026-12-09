"""WSGI entrypoint for Flask CLI and production servers (e.g. Gunicorn)."""

from app import create_app

app = create_app()
