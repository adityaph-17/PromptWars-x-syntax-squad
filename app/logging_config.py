"""Structured logging setup with automatic redaction of sensitive values."""

from __future__ import annotations

import json
import logging
import re
from datetime import datetime, timezone
from typing import Any

from flask import has_request_context, request


_SENSITIVE_PATTERN = re.compile(
    r"(password|passwd|secret|token|authorization|cookie|csrf|api_key|groq_api_key(?:_[123])?)\s*[:=]\s*[^\s,;]+",
    re.IGNORECASE,
)
_GROQ_KEY_PATTERN = re.compile(r"gsk_[A-Za-z0-9_-]+")


def redact_sensitive_text(message: str) -> str:
    """Mask credential-like key/value pairs and Groq API keys from log strings."""
    cleaned = _SENSITIVE_PATTERN.sub(r"\1=[REDACTED]", message)
    return _GROQ_KEY_PATTERN.sub("gsk_[REDACTED]", cleaned)


class StructuredLogFormatter(logging.Formatter):
    """Formats log records as single-line structured JSON."""

    def format(self, record: logging.LogRecord) -> str:
        payload: dict[str, Any] = {
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "level": record.levelname,
            "logger": record.name,
            "message": redact_sensitive_text(record.getMessage()),
        }

        if has_request_context():
            payload["method"] = request.method
            payload["path"] = request.path

        if record.exc_info and record.exc_info[0] is not None:
            payload["exception_type"] = record.exc_info[0].__name__

        return json.dumps(payload, default=str)


def configure_logging(app_logger: logging.Logger, level_name: str = "INFO") -> None:
    """Configure root and Flask app loggers with structured output."""
    numeric_level = getattr(logging, level_name.upper(), logging.INFO)
    handler = logging.StreamHandler()
    handler.setFormatter(StructuredLogFormatter())

    root_logger = logging.getLogger()
    root_logger.handlers.clear()
    root_logger.addHandler(handler)
    root_logger.setLevel(numeric_level)

    app_logger.handlers.clear()
    app_logger.propagate = True
    app_logger.setLevel(numeric_level)
