# Agent Trio — AI-Powered Event Planning and Management System

> **Current Stage:** Phase 1 — Foundation & Core Architecture (Authentication, PostgreSQL persistence, Flask application factory, and reusable UI design system).  
> **Note:** Event creation (Phase 2) and AI multi-agent planning (Phase 3+) are not yet implemented.

---

## Tech Stack (Phase 1)

- **Backend:** Python 3, Flask (application factory & modular blueprints)
- **Database & Migrations:** PostgreSQL, SQLAlchemy, Flask-Migrate (Alembic), `psycopg` (v3)
- **Validation & Security:** Pydantic, Argon2id (`argon2-cffi`), Flask-WTF CSRF protection, sliding-window login rate limiting, structured JSON logging with credential redaction
- **Frontend:** Server-rendered Jinja2 templates, reusable component macros, CSS design tokens, Vanilla JS (accessible password visibility toggles, confirmation modal, responsive navigation)
- **Testing:** Pytest against an isolated PostgreSQL test database

---

## Project Structure

```text
PromptWars-x-syntax-squad/
├── app/
│   ├── __init__.py              # Flask application factory (`create_app`)
│   ├── config.py                # Env-based config & startup validation
│   ├── extensions.py            # SQLAlchemy, Flask-Migrate, CSRFProtect
│   ├── errors.py                # Centralized HTML/JSON error handlers
│   ├── logging_config.py        # Structured logging with secret redaction
│   ├── models/                  # SQLAlchemy ORM models (`User`)
│   ├── routes/                  # `web` HTML routes & `/api/v1` REST routes
│   ├── schemas/                 # Pydantic input validation schemas
│   ├── security/                # Argon2 hashing, rate limiter, auth decorators
│   ├── services/                # Business logic (`auth_service`, `health_service`)
│   ├── static/                  # Shared CSS design system & Vanilla JS
│   └── templates/               # `base.html`, reusable macros/includes, Phase 1 views
├── docs/                        # Lifecycle documentation (`PROJECT_PLAN.md`, `TASK_TRACKER.md`, `CHANGELOG.md`)
├── migrations/                  # Alembic database migrations
├── tests/                       # Isolated Pytest test suite
├── .env.example                 # Environment variable placeholders
├── .gitignore                   # Excludes `.env`, `.venv/`, caches, and logs
├── pyproject.toml               # Pytest configuration
├── requirements.txt             # Pinned Python dependencies
└── run.py                       # Unified entry point (`python3 run.py` & `gunicorn run:app`)
```

---

## Local Setup Instructions

### 1. Create and Activate Virtual Environment
```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

### 2. Configure PostgreSQL Databases
Ensure PostgreSQL is running locally and create both a development database and an isolated test database:
```bash
psql -h 127.0.0.1 -d postgres -c "CREATE DATABASE agent_trio;"
psql -h 127.0.0.1 -d postgres -c "CREATE DATABASE agent_trio_test;"
```

### 3. Configure Environment Variables
Copy `.env.example` to `.env` (never commit `.env` to Git):
```bash
cp .env.example .env
```
Update `.env` with your local PostgreSQL connection string and a strong `SECRET_KEY`:
```bash
python3 -c "import secrets; print(secrets.token_urlsafe(48))"
```
Required variables:
- `FLASK_ENV`: `development`, `testing`, or `production`
- `SECRET_KEY`: Strong random string (at least 32 characters required in `production`; placeholder values are rejected at startup)
- `DATABASE_URL`: PostgreSQL SQLAlchemy URI (e.g., `postgresql+psycopg://<user>@127.0.0.1:5432/agent_trio`)
- `LOG_LEVEL`: `DEBUG`, `INFO`, `WARNING`, or `ERROR`

### 4. Run Database Migrations
```bash
flask --app run db upgrade
```

### 5. Run the Development Server
```bash
python3 run.py
```
Open `http://127.0.0.1:5000` in your browser.

For production WSGI serving:
```bash
gunicorn run:app
```

---

## Running Tests

Tests run against an isolated test database (`agent_trio_test` by default, or `TEST_DATABASE_URL` containing `test` in the database name) so development/production data is never touched:
```bash
.venv/bin/pytest
```

---

## Security & Deployment Notes

- **Session Cookies:** `HttpOnly` and `SameSite=Lax` are always enabled. `SESSION_COOKIE_SECURE=True` is enforced in `ProductionConfig` (requires HTTPS in production).
- **CSRF Protection:** Enabled for both HTML forms and state-changing `/api/v1/auth/*` endpoints (`X-CSRFToken` header or `csrf_token` form field).
- **Password Policy:** Minimum 8 characters with uppercase, lowercase, and a digit; hashed with Argon2id.
- **Rate Limiting:** Single-process in-memory sliding-window login rate limiter is active in Phase 1. Multi-worker production deployments should introduce a shared store (e.g., Redis) when scaling beyond one worker.
- **User Enumeration Protection:** Login returns identical generic `401` responses and executes constant-cost dummy Argon2 verification when an email is not registered.

---

## Documentation

Project planning, task status, and change history are maintained in:
- `docs/PROJECT_PLAN.md`
- `docs/TASK_TRACKER.md`
- `docs/CHANGELOG.md`
