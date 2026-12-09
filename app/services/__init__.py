"""Domain services layer."""

from app.services.auth_service import (
    AuthError,
    DuplicateEmailError,
    InvalidCredentialsError,
    authenticate_user,
    change_user_password,
    register_user,
    update_user_profile,
)
from app.services.event_service import (
    DuplicateEventError,
    EventError,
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

__all__ = [
    "AuthError",
    "DuplicateEmailError",
    "DuplicateEventError",
    "EventError",
    "EventNotFoundError",
    "EventPermissionError",
    "InvalidCredentialsError",
    "authenticate_user",
    "change_user_password",
    "check_database_health",
    "create_event",
    "delete_event",
    "get_user_event",
    "list_user_events",
    "merge_patch_with_event",
    "register_user",
    "update_event",
    "update_user_profile",
]
