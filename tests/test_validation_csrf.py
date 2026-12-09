"""Tests for Pydantic input validation, CSRF protection, and login rate limiting."""

from __future__ import annotations


def test_input_validation_rejects_weak_password_bad_email_and_bad_timezone(client, csrf_client):
    token = csrf_client()
    resp = client.post(
        "/api/v1/auth/register",
        json={
            "full_name": "A",
            "email": "not-an-email",
            "password": "weak",
            "confirm_password": "different",
            "timezone": "Invalid/Zone",
        },
        headers={"X-CSRFToken": token},
    )
    assert resp.status_code == 422
    details = resp.get_json()["error"]["details"]
    assert "full_name" in details
    assert "email" in details
    assert "password" in details
    assert "timezone" in details


def test_csrf_protection_blocks_requests_without_token(client):
    html_resp = client.post(
        "/login",
        data={"email": "user@example.com", "password": "Password123"},
    )
    assert html_resp.status_code == 400
    assert "Security Verification Failed" in html_resp.get_data(as_text=True)

    api_resp = client.post(
        "/api/v1/auth/login",
        json={"email": "user@example.com", "password": "Password123"},
    )
    assert api_resp.status_code == 400
    assert api_resp.get_json()["error"]["code"] == "CSRF_INVALID"


def test_login_rate_limiting_blocks_repeated_failures(client, csrf_client):
    token = csrf_client()
    for _ in range(5):
        attempt = client.post(
            "/api/v1/auth/login",
            json={"email": "victim@example.com", "password": "WrongPassword1"},
            headers={"X-CSRFToken": token},
        )
        assert attempt.status_code == 401

    blocked = client.post(
        "/api/v1/auth/login",
        json={"email": "victim@example.com", "password": "WrongPassword1"},
        headers={"X-CSRFToken": token},
    )
    assert blocked.status_code == 429
    assert blocked.get_json()["error"]["code"] == "RATE_LIMITED"
    assert "Retry-After" in blocked.headers
