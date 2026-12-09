"""Tests for protected routes, unauthenticated access, profile updates, and redirect safety."""

from __future__ import annotations

from tests.conftest import extract_csrf_token


def test_unauthenticated_access_blocked_on_html_and_api(client, csrf_client):
    assert client.get("/dashboard", follow_redirects=False).status_code == 302
    assert client.get("/profile", follow_redirects=False).status_code == 302

    api_me = client.get("/api/v1/auth/me")
    assert api_me.status_code == 401
    assert api_me.get_json()["error"]["code"] == "UNAUTHORIZED"

    token = csrf_client()
    api_logout = client.post("/api/v1/auth/logout", headers={"X-CSRFToken": token})
    assert api_logout.status_code == 401


def test_profile_update_and_password_change(client, csrf_client):
    token = csrf_client()
    client.post(
        "/api/v1/auth/register",
        json={
            "full_name": "Taylor Swift",
            "email": "taylor@example.com",
            "password": "OldPassword1",
            "confirm_password": "OldPassword1",
            "timezone": "UTC",
        },
        headers={"X-CSRFToken": token},
    )

    # Refresh CSRF token after session rotation on register
    token = csrf_client()

    # Update profile
    patch_resp = client.patch(
        "/api/v1/auth/me",
        json={"full_name": "Taylor A. Swift", "timezone": "Europe/London"},
        headers={"X-CSRFToken": token},
    )
    assert patch_resp.status_code == 200
    assert patch_resp.get_json()["data"]["user"]["full_name"] == "Taylor A. Swift"
    assert patch_resp.get_json()["data"]["user"]["timezone"] == "Europe/London"

    # Reject wrong current password
    bad_pw = client.post(
        "/api/v1/auth/change-password",
        json={
            "current_password": "WrongOldPassword1",
            "new_password": "NewPassword2",
            "confirm_new_password": "NewPassword2",
        },
        headers={"X-CSRFToken": token},
    )
    assert bad_pw.status_code == 401

    # Succeed with valid current password
    good_pw = client.post(
        "/api/v1/auth/change-password",
        json={
            "current_password": "OldPassword1",
            "new_password": "NewPassword2",
            "confirm_new_password": "NewPassword2",
        },
        headers={"X-CSRFToken": token},
    )
    assert good_pw.status_code == 200

    # Logout and verify new password works
    client.post("/api/v1/auth/logout", headers={"X-CSRFToken": token})
    token = csrf_client()
    login_resp = client.post(
        "/api/v1/auth/login",
        json={"email": "taylor@example.com", "password": "NewPassword2"},
        headers={"X-CSRFToken": token},
    )
    assert login_resp.status_code == 200


def test_open_redirect_is_blocked_on_login(client, csrf_client):
    token = csrf_client()
    client.post(
        "/api/v1/auth/register",
        json={
            "full_name": "Sam Kim",
            "email": "sam@example.com",
            "password": "Password123",
            "confirm_password": "Password123",
            "timezone": "UTC",
        },
        headers={"X-CSRFToken": token},
    )
    token = csrf_client()
    client.post("/api/v1/auth/logout", headers={"X-CSRFToken": token})

    login_page = client.get("/login?next=https://evil.example/phish")
    token = extract_csrf_token(login_page.get_data(as_text=True))
    resp = client.post(
        "/login",
        data={
            "csrf_token": token,
            "email": "sam@example.com",
            "password": "Password123",
            "next": "https://evil.example/phish",
        },
        follow_redirects=False,
    )
    assert resp.status_code == 302
    assert resp.headers["Location"].endswith("/dashboard")
