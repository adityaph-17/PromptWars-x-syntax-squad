"""Authentication, registration, and profile management business logic."""

from __future__ import annotations

from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError

from app.extensions import db
from app.models.user import User
from app.schemas.auth import (
    LoginInput,
    PasswordChangeInput,
    ProfileUpdateInput,
    RegisterInput,
)
from app.security.passwords import (
    hash_password,
    verify_password,
    verify_timing_safe_dummy,
)


class AuthError(Exception):
    """Base authentication domain error."""


class DuplicateEmailError(AuthError):
    """Raised when registering an email address that already exists."""


class InvalidCredentialsError(AuthError):
    """Raised when login or current password verification fails."""


def register_user(payload: RegisterInput) -> User:
    """Create a new user with an Argon2id hashed password inside a transaction."""
    normalized_email = payload.email.lower()
    existing = db.session.scalar(
        select(User).where(func.lower(User.email) == normalized_email)
    )
    if existing is not None:
        raise DuplicateEmailError(
            "Unable to complete registration. An account with this email may already exist."
        )

    user = User(
        email=normalized_email,
        full_name=payload.full_name,
        timezone=payload.timezone,
        password_hash=hash_password(payload.password),
        is_active=True,
    )

    try:
        db.session.add(user)
        db.session.commit()
    except IntegrityError as exc:
        db.session.rollback()
        raise DuplicateEmailError(
            "Unable to complete registration. An account with this email may already exist."
        ) from exc

    return user


def authenticate_user(payload: LoginInput) -> User:
    """Authenticate a user without leaking account existence or timing differences."""
    normalized_email = payload.email.lower()
    user = db.session.scalar(
        select(User).where(func.lower(User.email) == normalized_email)
    )

    if user is None:
        verify_timing_safe_dummy(payload.password)
        raise InvalidCredentialsError("Invalid email or password.")

    if not verify_password(user.password_hash, payload.password) or not user.is_active:
        raise InvalidCredentialsError("Invalid email or password.")

    return user


def update_user_profile(user: User, payload: ProfileUpdateInput) -> User:
    """Update authenticated user's non-credential profile fields."""
    user.full_name = payload.full_name
    user.timezone = payload.timezone
    db.session.commit()
    return user


def change_user_password(user: User, payload: PasswordChangeInput) -> None:
    """Verify current password and update password hash atomically."""
    if not verify_password(user.password_hash, payload.current_password):
        raise InvalidCredentialsError("Current password is incorrect.")

    user.password_hash = hash_password(payload.new_password)
    db.session.commit()
