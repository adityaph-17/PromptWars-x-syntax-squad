"""Business logic for Phase 2 Event Management with strict ownership checks."""

from __future__ import annotations

import uuid
from typing import Any

from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError

from app.extensions import db
from app.models.event import Event
from app.schemas.event import EventCreateInput, EventPatchInput


class EventError(Exception):
    """Base event domain exception."""


class EventNotFoundError(EventError):
    """Raised when an event does not exist or ID is malformed."""


class EventPermissionError(EventError):
    """Raised when a user attempts to access or modify another user's event."""


class DuplicateEventError(EventError):
    """Raised when creating/updating a duplicate event title at the same start time."""


def list_user_events(user_id: uuid.UUID) -> list[Event]:
    """Return all events owned by user_id ordered chronologically."""
    stmt = (
        select(Event)
        .where(Event.owner_user_id == user_id)
        .order_by(Event.start_at.asc(), Event.created_at.desc())
    )
    return list(db.session.scalars(stmt).all())


def get_user_event(event_id: str, user_id: uuid.UUID) -> Event:
    """Fetch an event and enforce strict owner authorization."""
    try:
        event_uuid = uuid.UUID(str(event_id))
    except ValueError as exc:
        raise EventNotFoundError("Event not found.") from exc

    event = db.session.get(Event, event_uuid)
    if event is None:
        raise EventNotFoundError("Event not found.")

    if event.owner_user_id != user_id:
        raise EventPermissionError("You do not have permission to access this event.")

    return event


def _ensure_not_duplicate(
    owner_user_id: uuid.UUID,
    title: str,
    start_at,
    *,
    exclude_event_id: uuid.UUID | None = None,
) -> None:
    stmt = select(Event).where(
        Event.owner_user_id == owner_user_id,
        func.lower(Event.title) == title.lower(),
        Event.start_at == start_at,
    )
    if exclude_event_id is not None:
        stmt = stmt.where(Event.id != exclude_event_id)
    if db.session.scalar(stmt) is not None:
        raise DuplicateEventError(
            "You already have an event with this name scheduled at the exact same start time."
        )


def create_event(user_id: uuid.UUID, payload: EventCreateInput) -> Event:
    """Create and persist a validated event owned strictly by user_id."""
    _ensure_not_duplicate(user_id, payload.title, payload.start_at)

    event = Event(
        owner_user_id=user_id,
        title=payload.title,
        description=payload.description,
        event_type=payload.event_type,
        start_at=payload.start_at,
        end_at=payload.end_at,
        timezone=payload.timezone,
        location=payload.location,
        guest_count=payload.guest_count,
        budget_total=payload.budget_total,
        currency=payload.currency,
        status="draft",
    )

    try:
        db.session.add(event)
        db.session.commit()
    except IntegrityError as exc:
        db.session.rollback()
        raise DuplicateEventError(
            "You already have an event with this name scheduled at the exact same start time."
        ) from exc

    return event


def merge_patch_with_event(event: Event, patch: EventPatchInput) -> EventCreateInput:
    """Merge partial PATCH fields onto an existing event and run full validation."""
    raw_patch = patch.model_dump(exclude_unset=True)
    merged: dict[str, Any] = {
        "title": raw_patch.get("title", event.title),
        "description": raw_patch.get("description", event.description),
        "event_type": raw_patch.get("event_type", event.event_type),
        "location": raw_patch.get("location", event.location),
        "timezone": raw_patch.get("timezone", event.timezone),
        "guest_count": raw_patch.get("guest_count", event.guest_count),
        "budget_total": raw_patch.get("budget_total", event.budget_total),
        "currency": raw_patch.get("currency", event.currency),
    }

    has_date_fields = any(
        key in raw_patch
        for key in ("event_date", "start_time", "end_time", "duration_minutes")
    )
    has_iso_fields = any(key in raw_patch for key in ("start_at", "end_at"))

    if has_iso_fields:
        merged["start_at"] = raw_patch.get("start_at", event.start_at)
        if "end_at" in raw_patch:
            merged["end_at"] = raw_patch["end_at"]
        elif "duration_minutes" in raw_patch:
            merged["duration_minutes"] = raw_patch["duration_minutes"]
        else:
            merged["end_at"] = event.end_at
    elif has_date_fields:
        local_start = event.local_start
        local_end = event.local_end
        merged["event_date"] = raw_patch.get("event_date", local_start.date())
        merged["start_time"] = raw_patch.get("start_time", local_start.time().replace(tzinfo=None))
        if "end_time" in raw_patch:
            merged["end_time"] = raw_patch["end_time"]
        elif "duration_minutes" in raw_patch:
            merged["duration_minutes"] = raw_patch["duration_minutes"]
        else:
            merged["end_time"] = local_end.time().replace(tzinfo=None)
    else:
        merged["start_at"] = event.start_at
        merged["end_at"] = event.end_at

    return EventCreateInput(**merged)


def update_event(
    event: Event,
    user_id: uuid.UUID,
    payload: EventCreateInput,
) -> Event:
    """Update an owned event atomically."""
    if event.owner_user_id != user_id:
        raise EventPermissionError("You do not have permission to modify this event.")

    _ensure_not_duplicate(
        user_id,
        payload.title,
        payload.start_at,
        exclude_event_id=event.id,
    )

    event.title = payload.title
    event.description = payload.description
    event.event_type = payload.event_type
    event.start_at = payload.start_at
    event.end_at = payload.end_at
    event.timezone = payload.timezone
    event.location = payload.location
    event.guest_count = payload.guest_count
    event.budget_total = payload.budget_total
    event.currency = payload.currency

    try:
        db.session.commit()
    except IntegrityError as exc:
        db.session.rollback()
        raise DuplicateEventError(
            "You already have an event with this name scheduled at the exact same start time."
        ) from exc

    return event


def delete_event(event: Event, user_id: uuid.UUID) -> None:
    """Delete an owned event inside a transaction."""
    if event.owner_user_id != user_id:
        raise EventPermissionError("You do not have permission to delete this event.")

    db.session.delete(event)
    db.session.commit()
