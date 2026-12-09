"""Argon2id password hashing and password policy checks."""

from __future__ import annotations

import re

from argon2 import PasswordHasher
from argon2.exceptions import InvalidHashError, VerificationError, VerifyMismatchError

_password_hasher = PasswordHasher()
_DUMMY_HASH: str = _password_hasher.hash("DummyPassword!999")

_UPPER_RE = re.compile(r"[A-Z]")
_LOWER_RE = re.compile(r"[a-z]")
_DIGIT_RE = re.compile(r"\d")


def hash_password(plain_password: str) -> str:
    """Hash a plaintext password using Argon2id with a random salt."""
    return _password_hasher.hash(plain_password)


def verify_password(password_hash: str, plain_password: str) -> bool:
    """Verify a plaintext password against a stored Argon2 hash."""
    if not password_hash or not plain_password:
        return False
    try:
        return _password_hasher.verify(password_hash, plain_password)
    except (VerifyMismatchError, InvalidHashError, VerificationError):
        return False


def verify_timing_safe_dummy(plain_password: str) -> None:
    """Run constant-cost dummy verification when an account is not found."""
    verify_password(_DUMMY_HASH, plain_password or "fallback")


def validate_password_policy(password: str) -> list[str]:
    """Return human-readable policy errors for weak passwords."""
    errors: list[str] = []
    if len(password) < 8:
        errors.append("Password must be at least 8 characters long.")
    if len(password) > 128:
        errors.append("Password must not exceed 128 characters.")
    if not _UPPER_RE.search(password):
        errors.append("Password must include at least one uppercase letter.")
    if not _LOWER_RE.search(password):
        errors.append("Password must include at least one lowercase letter.")
    if not _DIGIT_RE.search(password):
        errors.append("Password must include at least one number.")
    return errors
