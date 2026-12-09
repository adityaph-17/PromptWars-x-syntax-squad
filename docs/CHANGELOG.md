# Changelog — Agent Trio (PromptWars-x-syntax-squad)

All notable documentation, architecture, database, and implementation changes to this project will be documented in this file.

> **Policy:** Only completed and verified changes (documentation milestones or tested implementation work) are recorded under released/milestone entries. Planned features are never listed as implemented.

---

## [Unreleased]

- *Phase 2+ features (Event Management, AI Three-Agent Workflow, Rule Validation, Team RBAC) remain planned and unimplemented.*

---

## [0.3.3] - 2026-12-09 (macOS Dock Header & Expressive Royal Bento UI)

### Added
- Replaced standard top navbar with a floating frosted-glass **macOS Dock** header (`app/templates/components/_header.html`, `initMacosDock()` in `app/static/js/main.js`) featuring icon-labeled Dock items, spring magnification, active indicator dot, and neighbor-lift wave interaction.
- Added reusable `macos_window_bar` and `squircle_icon` macros in `app/templates/components/_macros.html` and applied macOS desktop window chrome across the Hero preview, Login, Register, Dashboard, Profile, and Contact panels.
- Added interactive segmented studio preview tabs (`Planning Trio`, `Sample Timeline`, `Budget Split`) in `app/templates/home/index.html` (`initStudioTabs()` in `app/static/js/main.js`).

### Modified
- Upgraded `app/static/css/main.css` with high-contrast Bento spotlight surfaces (Deep Green `#0F3D3A` and Velvet Bordeaux `#6C151E` blocks against `#F5DABF` Cream and `#FFFFFF` windows), 3D squircle icon badges, and ambient radial backdrop depth.
- Updated `tests/test_ui_components.py` to verify macOS Dock, window chrome, and studio tab behavior (26/26 Pytest tests passing).
- Updated `docs/TASK_TRACKER.md` (`P1-07`).

### Fixed
- *None.*

### Database Changes
- *None.*

### Removed
- *None.*

---

## [0.3.2] - 2026-12-09 (Silent 3D Craft & Real-World Informational Pages)

### Added
- Created 6 real-world informational and trust pages under `app/templates/pages/` and wired routes in `app/routes/web.py`:
  - `/terms` (`pages/terms.html` — Terms & Conditions)
  - `/privacy` (`pages/privacy.html` — Privacy Policy)
  - `/cookies` (`pages/cookies.html` — Cookie Policy)
  - `/security` (`pages/security.html` — Security & Trust)
  - `/faq` (`pages/faq.html` — Help Center & FAQ with accessible accordion)
  - `/roadmap` (`pages/roadmap.html` — Product Roadmap)
- Added tactile 3D CSS depth (layered 3D `.trio-showcase` card stage, beveled medallions, button elevation, card hover lift, ornamental `.royal-divider`) and silent `IntersectionObserver` scroll reveal (`initScrollReveal()` in `app/static/js/main.js`) with full `prefers-reduced-motion` support.
- Added automated test `test_informational_and_legal_pages_render_with_shared_design` in `tests/test_ui_components.py` (total: 26 passing tests).

### Modified
- Expanded `app/templates/components/_footer.html` to a 4-column layout linking all legal, trust, FAQ, roadmap, navigation, and account pages.
- Added Terms & Conditions and Privacy Policy consent links on `app/templates/auth/register.html` and FAQ link on `app/templates/home/index.html`.
- Updated `docs/TASK_TRACKER.md` (`P1-06`).

### Fixed
- *None.*

### Database Changes
- *None.*

### Removed
- *None.*

---

## [0.3.1] - 2026-12-09 (Royal Typography & User-Friendly Copy Polish)

### Added
- Added editorial font pairing (`Playfair Display` for display headings and `Plus Jakarta Sans` for UI text, with system font fallbacks) in `app/templates/base.html` and `app/static/css/main.css`.

### Modified
- Refined visual hierarchy, spacing, hairline Cream borders, and symmetrical 4-column feature grid in `app/static/css/main.css` and `app/templates/home/index.html`.
- Replaced technical/engineering phase phrasing across `app/templates/home/index.html`, `app/templates/dashboard/index.html`, and `app/templates/components/_footer.html` with clear, non-technical product language (`Available Now` / `Coming Soon`).
- Updated UI copy assertions in `tests/test_auth_security.py` and `tests/test_ui_components.py` (all 25 Pytest tests passing).

### Fixed
- *None.*

### Database Changes
- *None.*

### Removed
- *None.*

---

## [0.3.0] - 2026-12-09 (Public Landing Page & Official Brand Design System)

### Added
- Created public homepage (`app/templates/home/index.html`) served at `GET /` with five sections: Home/Hero (with 3-agent collaboration visual), About (problem statement + Mastermind/Workhorse/Devil's Advocate cards), Services/Features (with honest `Available Now` vs. `Planned` status badges), How It Works (6-step workflow), and Contact/Repository section.
- Added reusable `section_heading`, `feature_card`, and `agent_card` Jinja macros in `app/templates/components/_macros.html`.
- Added automated test `test_public_homepage_sections_links_and_official_design_system` in `tests/test_ui_components.py` (total: 25 passing tests).

### Modified
- Replaced previous color tokens in `app/static/css/main.css` with the Official Agent Trio Design System (`#6C151E` Bordeaux, `#0F3D3A` Green, `#F5DABF` Cream, `#FFFFFF` surfaces) across all pages, buttons, forms, navigation, cards, alerts, badges, modals, and footer.
- Updated `app/templates/components/_header.html` (sticky Green header with Home, About, Services, How It Works, Contact, Login/Sign Up, and authenticated Dashboard/Profile/Sign out links), `app/templates/components/_footer.html`, `app/templates/base.html`, and `app/static/js/main.js` (auto-close mobile nav on section link click).
- Updated `GET /` in `app/routes/web.py` to render the public landing page instead of redirecting to `/login`.
- Updated `docs/PROJECT_PLAN.md` (Section 8.2) and `docs/TASK_TRACKER.md` (`P1-05`).

### Fixed
- *None.*

### Database Changes
- *None.*

### Removed
- *None.*

---

## [0.2.1] - 2026-12-09 (Phase 1 Review & Deployment Adjustments)

### Added
- Added unified root entry point `run.py` supporting both `python run.py` (development) and `gunicorn run:app` / `flask --app run` (WSGI/CLI).
- Added `normalize_database_url()` in `app/config.py` to normalize `postgres://` and `postgresql://` URIs to `postgresql+psycopg://` for `psycopg` v3 compatibility.
- Enabled `ProxyFix` middleware in `app/__init__.py` for non-debug/non-testing environments behind reverse proxies.
- Added unit tests for `normalize_database_url()` and `run.py` export in `tests/test_app_startup.py` (total: 24 passing tests).

### Modified
- Updated `README.md` and `run.py` docstring to use `python3 run.py` (`python3 run.py`, `flask --app run db upgrade`, `gunicorn run:app`).
- Updated `migrations/env.py` `get_engine()` to prefer `db.engine` over deprecated `db.get_engine()`.

### Fixed
- Eliminated Flask-SQLAlchemy `get_engine()` deprecation warning during migrations/tests.

### Database Changes
- *None.*

### Removed
- Removed redundant root `wsgi.py` in favor of the single `run.py` entry point.

---

## [0.2.0] - 2026-12-09 (Phase 1 — Foundation & Core Architecture)

### Added
- **Project Foundation & Configuration:**
  - Initialized modular Flask application factory (`app/__init__.py`, `wsgi.py`), environment-based configuration with fail-fast validation (`app/config.py`), extension registry (`app/extensions.py`), and structured JSON logging with automatic credential redaction (`app/logging_config.py`).
  - Added `.env.example` (placeholders only), `.gitignore` (excluding `.env`, `.venv/`, caches, logs), `requirements.txt`, `pyproject.toml`, and `README.md` with setup, database, migration, security, and testing instructions.
- **Database & Migrations:**
  - Configured PostgreSQL + SQLAlchemy + Flask-Migrate (`migrations/versions/152666695aa9_create_users_table.py`).
  - Implemented `User` ORM model (`app/models/user.py`) with `UUID` primary key, lowercase unique email index (`ix_users_lower_email`), `TIMESTAMPTZ` timestamps, and `to_safe_dict()`.
- **Authentication, Security & APIs:**
  - Implemented Argon2id password hashing, constant-cost dummy timing verification, and password policy validation (`app/security/passwords.py`).
  - Implemented thread-safe sliding-window login rate limiter (`app/security/rate_limit.py`), session rotation, open-redirect protection, and `login_required`/`anonymous_only` guards (`app/security/decorators.py`).
  - Added Pydantic validation schemas (`app/schemas/auth.py`), auth & health services (`app/services/auth_service.py`, `app/services/health_service.py`), HTML routes (`app/routes/web.py`), and REST JSON API `/api/v1/*` (`app/routes/api_v1.py`: `/health`, `/auth/csrf`, `/auth/register`, `/auth/login`, `/auth/logout`, `/auth/me`, `/auth/change-password`).
  - Implemented centralized HTML and JSON error handlers (`app/errors.py`) for `400`/`CSRFError`, `403`, `404`, `429`, `500`, and `503`.
- **Reusable UI Design System & Phase 1 Screens:**
  - Built shared CSS design system (`app/static/css/main.css`), accessible Vanilla JS interactions (`app/static/js/main.js`), `base.html`, shared header/footer/modal includes, and reusable Jinja macros (`app/templates/components/_macros.html`) including accessible password visibility toggles.
  - Added Phase 1 screens: Login (`auth/login.html`), Registration (`auth/register.html`), Dashboard placeholder (`dashboard/index.html`), Profile & Settings (`profile/settings.html`), and Error pages (`errors/403.html`, `errors/404.html`, `errors/500.html`).
- **Automated Testing:**
  - Added isolated PostgreSQL Pytest suite (`tests/conftest.py`, `tests/test_app_startup.py`, `tests/test_auth_security.py`, `tests/test_protected_routes.py`, `tests/test_validation_csrf.py`, `tests/test_error_handlers.py`, `tests/test_ui_components.py`) with 22 passing tests.

### Modified
- Updated `docs/TASK_TRACKER.md` to mark verified Phase 1 tasks (`P1-01`, `P1-02`, `P1-03`, `P1-04`) as `Completed` and track remote GitHub setup (`P1-01b`) as `Pending`.

### Fixed
- *None.*

### Database Changes
- Created `users` table (`152666695aa9`) in PostgreSQL with `UUID` primary key, `ix_users_lower_email` unique index, `is_active`, and `TIMESTAMPTZ` audit columns.

### Removed
- *None.*

---

## [0.1.0] - 2026-12-09 (Planning Milestone)

### Added
- Completed comprehensive planning documentation in `docs/PROJECT_PLAN.md`:
  - Defined problem statement, objectives, and the three-agent planning workflow (`Mastermind → Workhorse → Rule-Based Validation → Devil's Advocate → Correction Loop (max 3 attempts) → Final Validation → Saved Plan → Dashboard`).
  - Documented confirmed technology baseline and explicitly tagged open decisions (`DEC-01` through `DEC-05`: AI provider, AI model, cloud provider, async execution mechanism, default currency).
  - Separated MVP features (`F-01`..`F-08`) from Post-MVP Priority 1 (`PM-01`..`PM-05`) and Priority 2 (`PM-06`..`PM-11`).
  - Documented proposed layered architecture, REST API endpoints (`/api/v1`), security design, and AI adapter/Pydantic contract specifications.
  - Added proposed PostgreSQL schema (11 tables with `NUMERIC`, `TIMESTAMPTZ`, `JSONB`, mutual-exclusivity ownership constraint, RBAC, and versioning) and Mermaid ER diagram (labeled proposed, not implemented).
  - Documented placeholder `.env.example` specification, UI/UX requirements across 11 screens, comprehensive edge-case/error-handling matrix (7 categories), testing strategy with mocked-AI test matrix, team role mappings (3–5 members), and Phases 0–8 roadmap.
- Expanded `docs/TASK_TRACKER.md` with actionable tasks across Phases 0–8 (`P0-01`..`P8-05`), including priorities, assigned roles, dependencies, `Pending`/`Completed` statuses, and acceptance criteria.

### Modified
- Updated `docs/PROJECT_PLAN.md` and `docs/TASK_TRACKER.md` from initial empty-workspace placeholders to the full Agent Trio planning blueprint.

### Fixed
- *None.*

### Database Changes
- *None implemented (schema in `docs/PROJECT_PLAN.md` is proposed only).*

### Removed
- *None.*

---

## [0.0.0] - 2026-12-09

### Added
- Initialized `docs/` directory and core lifecycle documentation files based on verified workspace inspection (empty workspace):
  - `docs/PROJECT_PLAN.md`
  - `docs/TASK_TRACKER.md`
  - `docs/CHANGELOG.md`

### Modified
- *None.*

### Fixed
- *None.*

### Database Changes
- *None.*

### Removed
- *None.*
