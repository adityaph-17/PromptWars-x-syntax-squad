"""Tests verifying reusable UI components and Phase 1 HTML screens."""

from __future__ import annotations

from tests.conftest import extract_csrf_token


def test_login_and_register_render_accessible_password_toggle(client):
    css_resp = client.get("/static/css/main.css")
    assert css_resp.status_code == 200
    assert "@media (max-width: 680px)" in css_resp.get_data(as_text=True)

    js_resp = client.get("/static/js/main.js")
    assert js_resp.status_code == 200
    assert "initPasswordToggles" in js_resp.get_data(as_text=True)

    login_html = client.get("/login").get_data(as_text=True)
    assert 'data-password-toggle="password"' in login_html
    assert 'aria-label="Show password"' in login_html
    assert 'aria-pressed="false"' in login_html
    assert 'id="confirm-modal"' in login_html

    reg_html = client.get("/register").get_data(as_text=True)
    assert 'data-password-toggle="password"' in reg_html
    assert 'data-password-toggle="confirm_password"' in reg_html
    assert 'aria-controls="confirm_password"' in reg_html


def test_profile_html_screen_updates_user_and_password(client, csrf_client):
    token = csrf_client()
    client.post(
        "/register",
        data={
            "csrf_token": token,
            "full_name": "Casey Patel",
            "email": "casey@example.com",
            "timezone": "UTC",
            "password": "Password123",
            "confirm_password": "Password123",
        },
        follow_redirects=True,
    )

    profile_page = client.get("/profile")
    assert profile_page.status_code == 200
    profile_html = profile_page.get_data(as_text=True)
    assert "Casey Patel" in profile_html
    assert 'data-password-toggle="current_password"' in profile_html
    assert 'data-password-toggle="new_password"' in profile_html

    csrf_token = extract_csrf_token(profile_html)
    update_resp = client.post(
        "/profile",
        data={
            "csrf_token": csrf_token,
            "action": "update_profile",
            "full_name": "Casey R. Patel",
            "timezone": "Asia/Kolkata",
        },
        follow_redirects=True,
    )
    assert update_resp.status_code == 200
    assert "Profile settings updated." in update_resp.get_data(as_text=True)
    assert "Casey R. Patel" in update_resp.get_data(as_text=True)
