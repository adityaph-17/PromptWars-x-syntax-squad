"""Pydantic input validation schemas for authentication and profile routes."""

from __future__ import annotations

from zoneinfo import available_timezones

from pydantic import BaseModel, ConfigDict, EmailStr, Field, ValidationError, field_validator

from app.security.passwords import validate_password_policy

_VALID_TIMEZONES = available_timezones() | {"UTC"}


def format_pydantic_errors(exc: ValidationError) -> dict[str, str]:
    """Convert Pydantic ValidationError into a clean field -> message dict."""
    field_errors: dict[str, str] = {}
    for err in exc.errors():
        loc = ".".join(str(part) for part in err.get("loc", ())) or "form"
        msg = err.get("msg", "Invalid value.")
        if msg.startswith("Value error, "):
            msg = msg[len("Value error, "):]
        field_errors.setdefault(loc, msg)
    return field_errors


class RegisterInput(BaseModel):
    """Validated user registration payload."""

    model_config = ConfigDict(str_strip_whitespace=True)

    full_name: str = Field(min_length=2, max_length=150)
    email: EmailStr
    password: str = Field(min_length=8, max_length=128)
    confirm_password: str = Field(min_length=1, max_length=128)
    timezone: str = Field(default="UTC", max_length=64)

    @field_validator("email", mode="after")
    @classmethod
    def normalize_email(cls, value: EmailStr) -> str:
        return str(value).strip().lower()

    @field_validator("full_name", mode="after")
    @classmethod
    def validate_full_name(cls, value: str) -> str:
        cleaned = " ".join(value.split())
        if len(cleaned) < 2:
            raise ValueError("Full name must be at least 2 characters.")
        return cleaned

    @field_validator("password", mode="after")
    @classmethod
    def check_password_strength(cls, value: str) -> str:
        policy_errors = validate_password_policy(value)
        if policy_errors:
            raise ValueError(policy_errors[0])
        return value

    @field_validator("confirm_password", mode="after")
    @classmethod
    def check_passwords_match(cls, value: str, info) -> str:
        password = info.data.get("password")
        if password is not None and value != password:
            raise ValueError("Passwords do not match.")
        return value

    @field_validator("timezone", mode="after")
    @classmethod
    def validate_timezone(cls, value: str) -> str:
        tz = value or "UTC"
        if tz not in _VALID_TIMEZONES:
            raise ValueError("Please select a valid IANA timezone.")
        return tz


class LoginInput(BaseModel):
    """Validated user login payload."""

    model_config = ConfigDict(str_strip_whitespace=True)

    email: EmailStr
    password: str = Field(min_length=1, max_length=128)

    @field_validator("email", mode="after")
    @classmethod
    def normalize_email(cls, value: EmailStr) -> str:
        return str(value).strip().lower()


class ProfileUpdateInput(BaseModel):
    """Validated profile update payload."""

    model_config = ConfigDict(str_strip_whitespace=True)

    full_name: str = Field(min_length=2, max_length=150)
    timezone: str = Field(min_length=1, max_length=64)

    @field_validator("full_name", mode="after")
    @classmethod
    def validate_full_name(cls, value: str) -> str:
        cleaned = " ".join(value.split())
        if len(cleaned) < 2:
            raise ValueError("Full name must be at least 2 characters.")
        return cleaned

    @field_validator("timezone", mode="after")
    @classmethod
    def validate_timezone(cls, value: str) -> str:
        if value not in _VALID_TIMEZONES:
            raise ValueError("Please select a valid IANA timezone.")
        return value


class PasswordChangeInput(BaseModel):
    """Validated password change payload."""

    current_password: str = Field(min_length=1, max_length=128)
    new_password: str = Field(min_length=8, max_length=128)
    confirm_new_password: str = Field(min_length=1, max_length=128)

    @field_validator("new_password", mode="after")
    @classmethod
    def check_new_password_strength(cls, value: str) -> str:
        policy_errors = validate_password_policy(value)
        if policy_errors:
            raise ValueError(policy_errors[0])
        return value

    @field_validator("confirm_new_password", mode="after")
    @classmethod
    def check_match(cls, value: str, info) -> str:
        new_pw = info.data.get("new_password")
        if new_pw is not None and value != new_pw:
            raise ValueError("New passwords do not match.")
        return value
