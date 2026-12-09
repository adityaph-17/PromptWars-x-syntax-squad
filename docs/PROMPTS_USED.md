# Prompts Used — Agent Trio

> **Scope:** Summarizes the actual engineering prompts executed with **Antigravity** to build Agent Trio across Phases 0–3 alongside the versioned runtime system prompts implemented inside `app/ai/prompts.py`.

---

## Part A — Engineering & Development Prompts

### 1. Documentation Governance & Planning (Phase 0)
- **Lifecycle Documentation Governance:** Established continuous maintenance rules for `docs/PROJECT_PLAN.md`, `docs/TASK_TRACKER.md`, and `docs/CHANGELOG.md`—requiring inspection before coding, verification before marking tasks complete, and zero fabricated features.
- **Architectural Blueprint Prompt (`P0-01`):** Produced the complete Agent Trio blueprint covering the three-agent model (`Mastermind`, `Workhorse`, `Devil's Advocate`), PostgreSQL schema (`NUMERIC`, `TIMESTAMPTZ`, `JSONB`), Mermaid ER diagram, edge-case matrix, environment configuration (`.env.example`), security standards, test matrix, and phased roadmap (`Confirmed` vs. `Proposed` vs. `TBD`).

### 2. Foundation & Authentication (Phase 1)
- **Phase 1 Core Architecture Prompt:** Built the modular Flask application factory (`app/__init__.py`, `app/config.py`, `app/extensions.py`), PostgreSQL `users` table + Alembic migration (`152666695aa9`), Argon2id password hashing, CSRF protection, login rate limiting, structured redacted logging, error pages (`403`, `404`, `500`), and root `run.py` entry point with 26 Pytest tests.
- **Phase 1 Review & Adjustment Prompt:** Audited `.gitignore`, `.env.example`, `run.py`, database URI normalization, reusable macros, and GitHub remote alignment without recreating working code.

### 3. UI/UX Development & Brand Redesign
- **Public Landing Page & Official Palette Prompt:** Built the public homepage (`#home`, `#about`, `#services`, `#how-it-works`, `#contact`) and mandated the official brand palette: Bordeaux (`#6C151E`), Green (`#0F3D3A`), and Cream (`#F5DABF`).
- **Craft, Legal Pages & Navigation Upgrade Prompts:** Added restrained scroll-reveal craft, desktop/mobile responsive header navigation (`dock-shell`), interactive studio preview tabs, and six real-world trust/info pages (`/terms`, `/privacy`, `/cookies`, `/security`, `/faq`, `/roadmap`).
- **SaaS UI/UX Redesign Prompt:** Elevated surface contrast onto warm porcelain (`#FBF8F4`) and crisp white (`#FFFFFF`) cards, refined typography, form controls, event cards, and AI Planning Studio workflow cards.
- **Final Frontend Polish Prompt:** Removed technical jargon (`GitHub`, `Groq`, `.env`, key slots, run UUIDs, token counts, internal phase tags) from user-facing templates/JS, restored secondary page CSS (`.faq-*`, `.roadmap-*`, `.error-*`), added currency datalist suggestions, and strengthened button/tab/modal accessibility.

### 4. Backend & Database (Phase 2)
- **Event Management & Core REST APIs Prompt:** Implemented the `events` PostgreSQL model (`01effa8bc910`), `NUMERIC(12, 2)` budgets, timezone-aware `TIMESTAMPTZ` bounds, ownership-enforced service layer, `/api/events` & `/api/v1/events` CRUD endpoints, dashboard views, and confirmed delete modals.
- **Phase 2 Verification & Bug-Fix Pass:** Fixed mixed-currency dashboard grouping (grouping totals by ISO currency), past-event editing vs. future-start creation rules, multi-day timezone/duration preservation, and unified `404` responses across API and HTML routes (`36` passing tests).

### 5. Groq Integration & Three-Agent AI Workflow (Phase 3)
- **Phase 3 Groq & Three-Agent Orchestration Prompt:** Confirmed Groq and `gpt-oss-120b` (`DEC-02`), implemented reusable `GroqClient` with strict `json_schema`, isolated API keys (`GROQ_API_KEY_1..3`), `Mastermind -> Workhorse -> Devil's Advocate` orchestration, `agent_runs` / `agent_logs` / `event_plans` PostgreSQL persistence (`f203d9c4460a`), duplicate `409` blocking, and the interactive AI Planning Studio.

### 6. Testing, Reliability & Debugging Prompts
- **Groq Rate-Limit Investigation & Fix Prompt:** Diagnosed live PostgreSQL `agent_logs` (`8,000 TPM` organization ceiling on Groq `gpt-oss-120b`), added `Retry-After` / `x-ratelimit-reset-tokens` parsing, bounded exponential backoff with jitter, proactive inter-stage TPM pacing, permanent quota separation (`AIQuotaExceededError`), and compacted inter-agent payloads.
- **Focused Code Review (`0927da8`) Prompt:** Replaced fixed stale-run wall-clock checks with stage-heartbeat lease recovery (`_compute_run_lease_seconds`, `_latest_run_activity`), strictly clamped retry waits `<= retry_max_wait_seconds`, added blank `AI_PROVIDER=` fallback, extended `Bearer` and JSON-quoted secret log redaction, and classified `json_validate_failed`.
- **Workhorse Output Reliability & Planning Checks Prompt:** Fixed `_enforce_strict_schema_node()` stripping `"title"` inside `"properties"`, introduced per-agent completion caps (`2400` / `4500` / `2600`) and `AITokenLimitError` (`502 AI_TOKEN_LIMIT_REACHED`), added deterministic `planning_checks.py` audits (budget equality, unrealistic catering per person, schedule bounds/overlaps, setup/teardown buffers, pre-event vs. day-of separation, and critical/unverified approval blocks), reaching **55/55 passing Pytest tests**.

---

## Part B — Runtime System Prompts (`app/ai/prompts.py`)

Each specialist agent receives strict JSON instructions paired with a Groq `json_schema` contract:

1. **`MASTERMIND_SYSTEM_PROMPT` (`mastermind_v1`):** Analyzes event constraints, produces `event_analysis`, `planning_strategy`, `task_categories` summing to `100%` target budget share (including contingency), `dependencies`, `assumptions` (flagging low budget-per-guest or tight duration), and `instructions_for_workhorse`.
2. **`WORKHORSE_SYSTEM_PROMPT` (`workhorse_v1`):** Converts Mastermind's compact strategy into complete structured JSON containing all 7 mandatory top-level sections (`plan_summary`, `currency`, `schedule_items` with `title` and `>=15m` setup/teardown blocks, `budget_allocations` summing to `event.budget_total` with `price_source: "ai_estimate"`, pre-event `checklist_tasks` with `title` and `due_days_before_event >= 1`, `resource_requirements`, and `planning_assumptions`).
3. **`DEVILS_ADVOCATE_SYSTEM_PROMPT` (`devils_advocate_v1`):** Audits Mastermind strategy and Workhorse draft plan for budget mismatches, unrealistic per-person costs, unverified venue capacity, schedule overlaps/missing buffers, and task timing gaps; enforces `backend_validation_required: true` and prohibits self-approval of unverified assumptions.
