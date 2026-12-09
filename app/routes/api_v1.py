"""Versioned REST JSON API (/api/v1 and /api/events) for Phase 1 & 2."""

from __future__ import annotations

from flask import Blueprint, current_app, jsonify, request, session
from flask_wtf.csrf import generate_csrf
from pydantic import ValidationError

from app.errors import json_error
from app.schemas.auth import (
    LoginInput,
    PasswordChangeInput,
    ProfileUpdateInput,
    RegisterInput,
    format_pydantic_errors,
)
from app.schemas.event import EventCreateInput, EventPatchInput
from app.security.decorators import load_current_user, login_required
from app.security.rate_limit import login_rate_limiter
from app.services.auth_service import (
    DuplicateEmailError,
    InvalidCredentialsError,
    authenticate_user,
    change_user_password,
    register_user,
    update_user_profile,
)
from app.services.event_service import (
    DuplicateEventError,
    EventNotFoundError,
    EventPermissionError,
    create_event,
    delete_event,
    get_user_event,
    list_user_events,
    merge_patch_with_event,
    update_event,
)
from app.services.health_service import check_database_health

api_v1_bp = Blueprint("api_v1", __name__, url_prefix="/api/v1")
api_events_bp = Blueprint("api_events", __name__, url_prefix="/api")


def _api_rate_limit_key(email: str) -> str:
    ip_addr = request.remote_addr or "unknown"
    return f"login:{ip_addr}:{email.strip().lower()}"


@api_v1_bp.get("/health")
def health():
    """Liveness and PostgreSQL connectivity endpoint."""
    db_ok = check_database_health()
    if not db_ok:
        return (
            jsonify(
                {
                    "data": {"status": "degraded", "database": "unavailable"},
                }
            ),
            503,
        )
    return jsonify({"data": {"status": "ok", "database": "connected"}}), 200


@api_v1_bp.get("/auth/csrf")
def api_csrf_token():
    """Issue a fresh CSRF token bound to the current session."""
    return jsonify({"data": {"csrf_token": generate_csrf()}}), 200


@api_v1_bp.post("/auth/register")
def api_register():
    """Register a new user account via JSON API."""
    body = request.get_json(silent=True)
    if not isinstance(body, dict):
        return json_error("INVALID_JSON", "Request body must be a valid JSON object.", 400)

    try:
        payload = RegisterInput(**body)
        user = register_user(payload)
    except ValidationError as exc:
        return json_error(
            "VALIDATION_ERROR",
            "Please correct the highlighted input errors.",
            422,
            details=format_pydantic_errors(exc),
        )
    except DuplicateEmailError as exc:
        return json_error("REGISTRATION_CONFLICT", str(exc), 409)

    session.clear()
    session["user_id"] = str(user.id)
    session.permanent = True
    current_app.logger.info("User registered via API id=%s", user.id)
    return jsonify({"data": {"user": user.to_safe_dict()}}), 201


@api_v1_bp.post("/auth/login")
def api_login():
    """Authenticate a user and establish a secure server-side session."""
    body = request.get_json(silent=True)
    if not isinstance(body, dict):
        return json_error("INVALID_JSON", "Request body must be a valid JSON object.", 400)

    raw_email = str(body.get("email", ""))
    rate_key = _api_rate_limit_key(raw_email)
    max_attempts = current_app.config["LOGIN_RATE_LIMIT_MAX_ATTEMPTS"]
    window_seconds = current_app.config["LOGIN_RATE_LIMIT_WINDOW_SECONDS"]

    limited, retry_after = login_rate_limiter.is_limited(
        rate_key,
        max_attempts=max_attempts,
        window_seconds=window_seconds,
    )
    if limited:
        return json_error(
            "RATE_LIMITED",
            "Too many failed login attempts. Please wait and try again.",
            429,
            headers={"Retry-After": str(retry_after)},
        )

    try:
        payload = LoginInput(**body)
        user = authenticate_user(payload)
    except ValidationError as exc:
        return json_error(
            "VALIDATION_ERROR",
            "Please provide a valid email and password.",
            422,
            details=format_pydantic_errors(exc),
        )
    except InvalidCredentialsError as exc:
        login_rate_limiter.record_failure(rate_key, window_seconds=window_seconds)
        return json_error("INVALID_CREDENTIALS", str(exc), 401)

    login_rate_limiter.clear(rate_key)
    session.clear()
    session["user_id"] = str(user.id)
    session.permanent = True
    current_app.logger.info("User signed in via API id=%s", user.id)
    return jsonify({"data": {"user": user.to_safe_dict()}}), 200


@api_v1_bp.post("/auth/logout")
@login_required
def api_logout():
    """Terminate the current authenticated session."""
    user = load_current_user()
    if user is not None:
        current_app.logger.info("User signed out via API id=%s", user.id)
    session.clear()
    return jsonify({"data": {"signed_out": True}}), 200


@api_v1_bp.get("/auth/me")
@login_required
def api_me():
    """Return the authenticated user's safe profile details."""
    user = load_current_user()
    return jsonify({"data": {"user": user.to_safe_dict()}}), 200


@api_v1_bp.patch("/auth/me")
@login_required
def api_update_me():
    """Update authenticated user's profile fields."""
    body = request.get_json(silent=True)
    if not isinstance(body, dict):
        return json_error("INVALID_JSON", "Request body must be a valid JSON object.", 400)

    user = load_current_user()
    try:
        payload = ProfileUpdateInput(**body)
        updated = update_user_profile(user, payload)
    except ValidationError as exc:
        return json_error(
            "VALIDATION_ERROR",
            "Invalid profile update values.",
            422,
            details=format_pydantic_errors(exc),
        )
    return jsonify({"data": {"user": updated.to_safe_dict()}}), 200


@api_v1_bp.post("/auth/change-password")
@login_required
def api_change_password():
    """Change authenticated user's password after verifying current password."""
    body = request.get_json(silent=True)
    if not isinstance(body, dict):
        return json_error("INVALID_JSON", "Request body must be a valid JSON object.", 400)

    user = load_current_user()
    try:
        payload = PasswordChangeInput(**body)
        change_user_password(user, payload)
    except ValidationError as exc:
        return json_error(
            "VALIDATION_ERROR",
            "Invalid password change payload.",
            422,
            details=format_pydantic_errors(exc),
        )
    except InvalidCredentialsError as exc:
        return json_error("INVALID_CREDENTIALS", str(exc), 401)

    return jsonify({"data": {"password_updated": True}}), 200


# ==============================================================================
# Phase 2: Event Management REST Endpoints (/api/v1/events & /api/events)
# ==============================================================================


def _load_owned_event_or_error(event_id: str):
    user = load_current_user()
    try:
        return get_user_event(event_id, user.id), None
    except EventNotFoundError as exc:
        return None, json_error("NOT_FOUND", str(exc), 404)
    except EventPermissionError as exc:
        return None, json_error("FORBIDDEN", str(exc), 403)


@api_v1_bp.get("/events")
@api_events_bp.get("/events")
@login_required
def api_list_events():
    """List all events owned by the authenticated user."""
    user = load_current_user()
    events = list_user_events(user.id)
    return (
        jsonify(
            {
                "data": {
                    "events": [event.to_dict() for event in events],
                    "count": len(events),
                }
            }
        ),
        200,
    )


@api_v1_bp.post("/events")
@api_events_bp.post("/events")
@login_required
def api_create_event():
    """Create a validated event owned strictly by the authenticated user."""
    body = request.get_json(silent=True)
    if not isinstance(body, dict):
        return json_error("INVALID_JSON", "Request body must be a valid JSON object.", 400)

    user = load_current_user()
    try:
        payload = EventCreateInput(**body)
        event = create_event(user.id, payload)
    except ValidationError as exc:
        return json_error(
            "VALIDATION_ERROR",
            "Please correct the highlighted event details.",
            422,
            details=format_pydantic_errors(exc),
        )
    except DuplicateEventError as exc:
        return json_error("DUPLICATE_EVENT", str(exc), 409)

    current_app.logger.info("Event created id=%s owner=%s", event.id, user.id)
    return jsonify({"data": {"event": event.to_dict()}}), 201


@api_v1_bp.get("/events/<string:event_id>")
@api_events_bp.get("/events/<string:event_id>")
@login_required
def api_get_event(event_id: str):
    """Retrieve a single event owned by the authenticated user."""
    event, err_response = _load_owned_event_or_error(event_id)
    if err_response is not None:
        return err_response
    return jsonify({"data": {"event": event.to_dict()}}), 200


@api_v1_bp.put("/events/<string:event_id>")
@api_events_bp.put("/events/<string:event_id>")
@api_v1_bp.patch("/events/<string:event_id>")
@api_events_bp.patch("/events/<string:event_id>")
@login_required
def api_update_event(event_id: str):
    """Update an owned event via full replacement (PUT) or partial update (PATCH)."""
    event, err_response = _load_owned_event_or_error(event_id)
    if err_response is not None:
        return err_response

    body = request.get_json(silent=True)
    if not isinstance(body, dict):
        return json_error("INVALID_JSON", "Request body must be a valid JSON object.", 400)

    user = load_current_user()
    try:
        if request.method == "PUT":
            payload = EventCreateInput(**body)
        else:
            patch = EventPatchInput(**body)
            payload = merge_patch_with_event(event, patch)
        updated = update_event(event, user.id, payload)
    except ValidationError as exc:
        return json_error(
            "VALIDATION_ERROR",
            "Please correct the highlighted event details.",
            422,
            details=format_pydantic_errors(exc),
        )
    except DuplicateEventError as exc:
        return json_error("DUPLICATE_EVENT", str(exc), 409)

    current_app.logger.info("Event updated id=%s owner=%s", updated.id, user.id)
    return jsonify({"data": {"event": updated.to_dict()}}), 200


@api_v1_bp.delete("/events/<string:event_id>")
@api_events_bp.delete("/events/<string:event_id>")
@login_required
def api_delete_event(event_id: str):
    """Delete an owned event."""
    event, err_response = _load_owned_event_or_error(event_id)
    if err_response is not None:
        return err_response

    user = load_current_user()
    delete_event(event, user.id)
    current_app.logger.info("Event deleted id=%s owner=%s", event_id, user.id)
    return jsonify({"data": {"deleted": True, "event_id": event_id}}), 200
