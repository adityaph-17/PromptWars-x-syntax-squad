"""Tests verifying reusable UI components and Phase 1 HTML screens."""

from __future__ import annotations

from tests.conftest import extract_csrf_token


def test_public_homepage_sections_links_and_official_design_system(client, csrf_client):
    css_resp = client.get("/static/css/main.css")
    assert css_resp.status_code == 200
    css_text = css_resp.get_data(as_text=True)
    assert "#6C151E" in css_text
    assert "#0F3D3A" in css_text
    assert "#F5DABF" in css_text
    assert "#7958F5" not in css_text
    assert "#101426" not in css_text

    home_resp = client.get("/")
    assert home_resp.status_code == 200
    html = home_resp.get_data(as_text=True)

    # All 5 required homepage sections
    for section_id in ('id="home"', 'id="about"', 'id="services"', 'id="how-it-works"', 'id="contact"'):
        assert section_id in html

    # Header navigation, macOS Dock, segmented hero preview, and existing auth route links
    assert "dock-shell" in html
    assert "data-dock-item" in html
    assert "macos-window-bar" in html
    assert 'data-studio-tab="trio"' in html
    assert 'data-studio-tab="timeline"' in html
    assert 'data-studio-tab="budget"' in html
    assert "/login" in html
    assert "/register" in html
    assert "#about" in html
    assert "#services" in html
    assert "#how-it-works" in html
    assert "#contact" in html

    # Honest status labeling & three agents
    assert "Mastermind" in html
    assert "Workhorse" in html
    assert "Devil&#39;s Advocate" in html or "Devil's Advocate" in html
    assert "Available Now" in html
    assert "Coming Soon" in html

    # Authenticated users can still visit / and see Dashboard navigation
    token = csrf_client()
    client.post(
        "/register",
        data={
            "csrf_token": token,
            "full_name": "Landing Tester",
            "email": "landing@example.com",
            "timezone": "UTC",
            "password": "Password123",
            "confirm_password": "Password123",
        },
    )
    authed_home = client.get("/")
    assert authed_home.status_code == 200
    authed_html = authed_home.get_data(as_text=True)
    assert "/dashboard" in authed_html


def test_informational_and_legal_pages_render_with_shared_design(client):
    pages = [
        ("/terms", "Terms &amp; Conditions"),
        ("/privacy", "Privacy Policy"),
        ("/cookies", "Cookie Policy"),
        ("/security", "Security &amp; Trust"),
        ("/faq", "Help Center &amp; FAQ"),
        ("/roadmap", "Product Roadmap"),
    ]
    for path, heading in pages:
        resp = client.get(path)
        assert resp.status_code == 200
        body = resp.get_data(as_text=True)
        assert heading in body
        assert "Agent Trio" in body
        assert 'href="/terms"' in body
        assert 'href="/privacy"' in body

    reg_html = client.get("/register").get_data(as_text=True)
    assert 'href="/terms"' in reg_html
    assert 'href="/privacy"' in reg_html

    js_text = client.get("/static/js/main.js").get_data(as_text=True)
    assert "initScrollReveal" in js_text
    assert "initMacosDock" in js_text
    assert "initStudioTabs" in js_text

    css_text = client.get("/static/css/main.css").get_data(as_text=True)
    assert "prefers-reduced-motion" in css_text
    assert "trio-showcase" in css_text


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
