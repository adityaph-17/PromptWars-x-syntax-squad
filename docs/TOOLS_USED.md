# Tools & Technologies Used — Agent Trio

> **Source of Truth:** Verified directly against `requirements.txt`, `pyproject.toml`, `app/`, `migrations/`, and `tests/`. Planned future tools are clearly separated from implemented tools.

---

## 1. Programming Languages

| Language | Role in Project |
|---|---|
| **Python (`3.14.2`)** | Backend Flask application factory, business services, SQLAlchemy models, Pydantic validation, Groq integration, and Pytest suite |
| **HTML5 & Jinja2** | Semantic templates (`base.html`, reusable macros `_macros.html`, landing, auth, dashboard, event forms, and Planning Studio views) |
| **CSS3** | Centralized `:root` design system (`app/static/css/main.css`) with official Bordeaux (`#6C151E`), Green (`#0F3D3A`), and Cream (`#F5DABF`) palette, Flexbox/Grid layouts, and responsive breakpoints |
| **JavaScript (Vanilla)** | Lightweight client-side interactions (`app/static/js/main.js`) with zero external JS framework dependencies |
| **SQL** | PostgreSQL schema constraints, partial unique indexes, and test isolation (`TRUNCATE ... CASCADE`) |

---

## 2. Backend Frameworks & Python Libraries (`requirements.txt`)

| Package | Version | Purpose |
|---|---|---|
| **Flask** | `3.1.2` | Web application framework, modular blueprints (`web`, `api_v1`, `api_events`), sessions, and Jinja2 templating |
| **Flask-SQLAlchemy / SQLAlchemy** | `3.1.1` / `2.0.40` | Relational ORM models (`User`, `Event`, `AgentRun`, `AgentLog`, `EventPlan`), `NUMERIC(12, 2)`, `TIMESTAMPTZ`, and `JSONB` |
| **Flask-Migrate / Alembic** | `4.1.0` / `1.15.2` | Versioned database migrations (`152666695aa9`, `01effa8bc910`, `f203d9c4460a`) |
| **Flask-WTF** | `1.2.2` | CSRF protection (`CSRFProtect`) across HTML forms and JSON mutation endpoints |
| **psycopg (`[binary]`)** | `3.3.6` | PostgreSQL database driver |
| **Pydantic (`[email]`)** | `2.12.5` | Strict request payload validation (auth, profile, events) and strict AI JSON output validation (`ConfigDict(extra="forbid")`) |
| **argon2-cffi** | `23.1.0` | Password hashing (`Argon2id`) and verification (`app/security/passwords.py`) |
| **python-dotenv** | `1.2.2` | Loading `.env` configuration in development (`app/__init__.py`) |
| **Werkzeug `ProxyFix`** | (via Flask) | Reverse-proxy header handling in production/non-debug mode |
| **groq** | `1.0.0` | Official Python SDK for Groq chat completions and rate-limit response header inspection |
| **httpx** | (Groq SDK dep) | Underlying HTTP client; used in mocked Pytest exception tests (`APITimeoutError`, `RateLimitError`, `BadRequestError`) |
| **pytest** | `8.3.5` | Automated unit, integration, security, and mocked AI workflow test suite (`pyproject.toml`) |

---

## 3. Database & Data Persistence

- **PostgreSQL** (`127.0.0.1:5432`):
  - `agent_trio` — Local development database.
  - `agent_trio_test` — Isolated test database truncated between Pytest runs.
  - **Implemented Tables:** `users`, `events`, `agent_runs`, `agent_logs`, `event_plans`, `alembic_version`.
- **`psql` CLI & DBeaver:** Used locally for inspecting schema structure, migrations, and execution logs.

---

## 4. AI Models & APIs

| Component | Configuration / Details |
|---|---|
| **AI Provider** | Groq (`AI_PROVIDER=groq`, implemented via `GroqClient` in `app/ai/client.py`) |
| **Model** | Groq-hosted `gpt-oss-120b` (configured via `GROQ_MODEL`) with strict JSON Schema enforcement (`response_format={"type": "json_schema", "strict": true}`) |
| **Per-Agent API Key Slots** | `GROQ_API_KEY_1` (Mastermind), `GROQ_API_KEY_2` (Workhorse), `GROQ_API_KEY_3` (Devil's Advocate) |
| **Token & Retry Controls** | `GROQ_TIMEOUT=60`, `GROQ_MAX_RETRIES=3`, `GROQ_MAX_RETRY_WAIT=25`, `GROQ_MAX_TOKENS_MASTERMIND=2400`, `GROQ_MAX_TOKENS_WORKHORSE=4500`, `GROQ_MAX_TOKENS_DEVILS_ADVOCATE=2600` |

---

## 5. External Services & Assets

- **Groq Cloud API (`https://api.groq.com`):** Remote LLM inference for the three planning agents.
- **Google Fonts:** `Playfair Display` and `Plus Jakarta Sans` typography stylesheets loaded in `app/templates/base.html`.
- **GitHub (`origin`):** Source repository hosting (`adityaph-17/PromptWars-x-syntax-squad`).

---

## 6. Development, Quality & Deployment Tools

| Tool | Role | Status |
|---|---|---|
| **Antigravity** | Agentic AI engineering IDE & coding assistant used for planning, architecture, implementation, debugging, testing, and documentation management | Active |
| **Git** | Local version control (`main` branch, atomic feature/fix commits) | Active |
| **Python `.venv` & `pip`** | Isolated dependency environment | Active |
| **Flask CLI (`flask --app run db ...`)** | Migration generation and upgrades | Active |
| **`run.py`** | Root application entry point (`python3 run.py`) | Active |
| **Python `compileall` & Pytest** | Bytecode syntax verification and 55 automated tests (`python -m pytest -v`) | Active |
| **Gunicorn (`26.2.0`)** | Production WSGI server dependency in `requirements.txt` | Installed / Deployment Target |
| **Cloud Host, Redis Worker, Chart.js, SMTP/OTP** | Documented in `docs/PROJECT_PLAN.md` for future phases | Planned (Not Implemented) |
