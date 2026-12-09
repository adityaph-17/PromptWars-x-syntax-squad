# Project Plan — Agent Trio: AI-Powered Event Planning and Management System

> **Workspace:** `/Users/aditya/Documents/project/PromptWars-x-syntax-squad`
> **Last Verified Against Codebase:** 2026-12-09
> **Current Project Phase:** Phase 3 Complete (Groq Three-Agent AI Workflow, Pydantic Schemas, Persistence, REST APIs, and AI Studio UI verified). Phase 4+ deterministic validation/correction loop and team features remain planned.

---

## Status Classification Legend

Every architectural choice, feature, and technical specification in this document is explicitly tagged with one of the following statuses:

- **Confirmed** — Approved baseline requirement or technology decision from the project specification.
- **Proposed** — Architecturally recommended design awaiting implementation and verification; subject to team review.
- **TBD – Decision Required** — Open decision that must be finalized by stakeholders before dependent implementation begins.

> **Truthfulness Rule:** All application features, database tables, API endpoints, AI workflows, edge-case handlers, and tests described in this blueprint are **Planned (Not Implemented)** until actual code is written and verified through testing.

---

## 1. Pending Decisions & Open Questions (**TBD – Decision Required**)

| ID | Decision Topic | Impacted Areas | Current State |
|---|---|---|---|
| **DEC-01** | AI Provider selection | `AI_PROVIDER`, Groq SDK integration, rate limits | **Confirmed: Groq** (implemented in Phase 3) |
| **DEC-02** | Initial AI Model selection (single Groq model shared across all three agents initially) | `GROQ_MODEL`, structured `json_schema` output, token limits | **Confirmed: `openai/gpt-oss-120b`** (approved by stakeholder in Phase 3) |
| **DEC-03** | Cloud Deployment Provider & Managed PostgreSQL host | Hosting, CI/CD, secrets, TLS, backup strategy | **TBD – Decision Required** |
| **DEC-04** | Async Execution Mechanism for MVP (synchronous HTTP vs. background thread/Redis worker) | `REDIS_URL`, AI Progress UI polling, request timeouts | **TBD – Decision Required** (Redis optional initially) |
| **DEC-05** | Default Currency & Localization Rules | `budget_items`, `events` currency column, UI formatting | **TBD – Decision Required** |

---

## 2. Project Overview, Problem Statement & Proposed Solution (**Confirmed**)

### 2.1 Problem Statement
Event planning requires coordinating interconnected constraints across budgets, timelines, guest counts, physical resources, venues, and execution checklists. Manual planning frequently leads to:
- Budget overruns and omitted contingency buffers.
- Scheduling conflicts, overlapping activities, and missing setup/teardown windows.
- Forgotten tasks, unclear ownership, and inadequate risk mitigation.

Conversely, relying on a single-pass generative AI prompt produces plans that often contain arithmetic errors, unrealistic estimates, fabricated vendor prices, and overlooked operational constraints.

### 2.2 Objectives
1. Provide a structured web platform where individuals and teams can define event parameters and generate actionable, end-to-end event plans.
2. Combine multi-perspective AI reasoning (strategy, execution, critical review) with **deterministic backend rule validation** so math, dates, overlaps, and capacities are mathematically sound.
3. Enforce a bounded self-correction loop (maximum of **3 correction attempts**, configurable) and block a plan from being marked `verified` if unresolved issues remain.
4. Maintain a **provider-independent AI architecture** starting with one shared model (with distinct per-agent system instructions) that can scale to multiple models/providers later.
5. Support both personal events and team/organization-owned events with role-based access control (RBAC) and plan versioning.

### 2.3 Proposed Solution — The Three-Agent Collaboration Model
Users enter structured event parameters (event type, date/time window, duration, guest count, total budget, location, and preferences). Three specialized AI agents collaborate through structured JSON contracts:

1. **Mastermind (Strategist):** Analyses event requirements and constraints, decomposes work into logical phases and task categories, identifies required resources and dependencies, and produces the high-level planning strategy.
2. **Workhorse (Planner & Executor):** Translates the strategy into concrete time-boxed schedules, category-wise budget allocations, resource specifications, priorities, deadlines, and actionable checklists. Applies structured corrections when requested.
3. **Devil's Advocate (Auditor & Risk Reviewer):** Independently inspects the generated plan for logical gaps, operational risks, missing prerequisites, unrealistic assumptions, and constraint violations, returning structured correction directives.

### 2.4 End-to-End Planning Workflow (**Confirmed**)

```text
User Input
   │
   ▼
Mastermind (Strategy & Decomposition)
   │
   ▼
Workhorse (Schedule, Budget, Resources & Checklist)
   │
   ▼
Rule-Based Validation (Deterministic Python Engine)
   │
   ▼
Devil's Advocate (Audit & Issue Detection)
   │
   ├──[Issues Found & attempts < max_attempts (default: 3)]──► Correction Loop (Workhorse applies fixes) ──► Re-validate
   │
   ▼
Final Validation (Hard Constraint Gate)
   │
   ▼
Saved Plan Version (status = 'verified' ONLY if 0 unresolved critical/blocking issues; else 'needs_review')
   │
   ▼
Interactive Dashboard
```

---

## 3. Technology Baseline

| Component | Technology | Status | Notes |
|---|---|---|---|
| Frontend | HTML5, CSS3, Vanilla JavaScript | **Confirmed** | Avoid unnecessary JS frameworks/dependencies |
| Backend | Python, Flask | **Confirmed** | Modular blueprints + service layer |
| Database | PostgreSQL | **Confirmed** | Relational source of truth + JSONB for agent payloads |
| ORM | SQLAlchemy | **Confirmed** | Flask-SQLAlchemy integration |
| Migrations | Flask-Migrate (Alembic) | **Confirmed** | Versioned schema migrations |
| Validation | Pydantic | **Confirmed** | Request/response & AI JSON schema enforcement |
| AI Integration | Provider-independent adapter | **Confirmed** | Single model initially; multi-model capable later |
| API Style | REST + JSON | **Confirmed** | Standardized JSON response & error envelopes |
| Charts | Chart.js | **Confirmed** | Budget breakdown & progress visualizations |
| Testing | Pytest | **Confirmed** | Unit, integration, mocked AI workflow, security tests |
| Version Control | Git + GitHub | **Confirmed** | Feature branches + PR review workflow |
| Deployment | Cloud hosting | **Confirmed** | Specific vendor is **TBD – Decision Required** |
| AI Provider & Model | Groq (`groq==1.0.0`) / `openai/gpt-oss-120b` | **Confirmed & Implemented (Phase 3)** | Dedicated `GROQ_API_KEY_1..3` slots with shared `GroqClient` |
| Background Queue | Redis + Worker | **Proposed (Optional)** | Optional initially; introduce if async jobs are needed |

---

## 4. Features and Scope (Planned)

> **Scope Separation Rule:** Post-MVP features are strictly excluded from MVP acceptance criteria and must not block MVP completion.

### 4.1 MVP Features (**Confirmed Scope — Planned**)

#### F-01: User Authentication & Profile Management
- **Purpose:** Securely onboard users, authenticate sessions, and manage personal profile settings.
- **Behaviour:** Users register with email and password, log in/out, view/update profile details (name, timezone), and change passwords. Passwords hashed with a strong adaptive algorithm (e.g., Argon2 or bcrypt — **Proposed**).
- **Dependencies:** `users` table, Flask session/auth middleware, Pydantic input schemas.
- **Acceptance Criteria:**
  - Registration rejects duplicate emails, malformed emails, and weak passwords.
  - Plaintext passwords are never stored or logged.
  - Unauthenticated requests to protected endpoints/pages return `401` or redirect to login.

#### F-02: Event Management (CRUD)
- **Purpose:** Allow users or organizations to create, inspect, update, and delete events.
- **Behaviour:** Users supply title, event type, start/end datetime (or date + duration), timezone, guest count, budget amount, currency, location, and preferences. Soft-delete or cascade-delete requires explicit UI confirmation.
- **Dependencies:** F-01, `events` table, ownership/RBAC checks.
- **Acceptance Criteria:**
  - Users can only view/edit/delete events they own or belong to with appropriate role permissions.
  - Invalid inputs (past dates, negative budget, zero/negative guests) are rejected with field-level errors.

#### F-03: Three-Agent Collaboration Engine
- **Purpose:** Orchestrate Mastermind, Workhorse, and Devil's Advocate to produce a structured, reviewed event plan.
- **Behaviour:** Executes agents sequentially with structured JSON contracts and shared context (`agent_runs`), logs every call (`agent_logs`), runs deterministic validation, and executes up to `MAX_CORRECTION_ATTEMPTS` (default `3`, configurable) correction loops when Devil's Advocate or rule validation flags issues.
- **Dependencies:** F-02, AI Adapter, Pydantic schemas, Rule-Based Validation (F-05).
- **Acceptance Criteria:**
  - Each agent run creates an auditable `agent_runs` record and per-step `agent_logs` entries.
  - Correction loop terminates cleanly at 0 unresolved blocking issues or upon reaching the configured attempt cap (`3`).
  - Provider failures/timeouts do not corrupt existing saved plans.

#### F-04: Generated Plan Artifacts (Schedule, Budget, Resources, Checklists)
- **Purpose:** Persist structured, editable operational data in relational tables rather than opaque blobs.
- **Behaviour:** Populates `schedule_items` (time slots, buffers, locations), `budget_items` (categories, estimated amounts, price source tags), `tasks` (priorities, deadlines, resource notes, statuses), and overall strategy/risk notes.
- **Dependencies:** F-03, `event_plans`, `schedule_items`, `budget_items`, `tasks`.
- **Acceptance Criteria:**
  - All generated schedule items, budget lines, and tasks are stored in normalized tables linked to a specific `event_plans` version.
  - Users can inspect and manually edit individual items after generation.

#### F-05: Deterministic Rule-Based Validation
- **Purpose:** Catch mathematical, temporal, and constraint errors deterministically without trusting LLM arithmetic.
- **Behaviour:** Validates date boundaries (no past dates, items fall within event start/end), budget math (sum of `budget_items` ≤ total event budget unless flagged, emergency buffer check, positive amounts), schedule overlaps, setup/teardown buffers, guest capacity alignment, and essential task coverage.
- **Dependencies:** F-04, `review_issues`.
- **Acceptance Criteria:**
  - Rule engine runs both during the correction loop and as the final gate before saving plan status.
  - Any failing rule generates a structured `review_issues` record with severity (`critical`, `warning`, `info`) and remediation hint.

#### F-06: Plan Lifecycle, Versioning & Review Issues
- **Purpose:** Support iterative refinement, manual edits, approval, and version comparison while enforcing verification integrity.
- **Behaviour:** Each generation or major snapshot creates an incremented `version_number` in `event_plans`. Users can view unresolved `review_issues`, edit items, re-run validation, compare two versions side-by-side (budget/schedule/task diffs), and approve a plan.
- **Dependencies:** F-04, F-05.
- **Acceptance Criteria:**
  - A plan **cannot** transition to `verified` or `approved` status if any `critical` or unresolved blocking `review_issues` remain open.
  - Version history preserves prior snapshots immutably for audit and comparison.

#### F-07: Interactive Dashboard
- **Purpose:** Provide a unified operational view of an event and its active plan.
- **Behaviour:** Displays event summary, verification status banner (showing unresolved issues if any), chronological schedule timeline, Chart.js budget distribution chart, checklist completion progress bar, latest agent run status, and Devil's Advocate/validation review report.
- **Dependencies:** F-02 through F-06, Chart.js.
- **Acceptance Criteria:**
  - Dashboard renders accurate totals computed from database records.
  - Loading, empty, error, and success states are cleanly handled without broken charts or layout shifts.

#### F-08: Team Collaboration & Organization RBAC
- **Purpose:** Enable teams to co-manage events within shared workspaces.
- **Behaviour:** Users can create organizations, invite/add existing users by email, assign roles (`Owner`, `Admin`, `Member`), transfer/create organization-owned events, and assign `tasks` to organization members. An event is exclusively personal OR organization-owned.
- **Dependencies:** F-01, F-02, `organizations`, `organization_members`.
- **Acceptance Criteria:**
  - Database constraint prevents an event from having both `owner_user_id` and `organization_id` set simultaneously.
  - Role matrix is enforced on every endpoint (`Owner`: full org/billing/deletion control; `Admin`: manage members & events; `Member`: view/edit assigned tasks & collaborate per policy).

---

### 4.2 Post-MVP Features (Strictly Separate from MVP)

#### Post-MVP Priority 1 (**Planned – Phase 7A**)
| ID | Feature | Purpose | Dependencies | Acceptance Criteria (High-Level) |
|---|---|---|---|---|
| **PM-01** | What-If Simulation | Model impact of changing guest count, budget, or duration without overwriting active plan | F-05, F-06 | Simulation calculates deterministic delta & optional AI adjustment in preview mode |
| **PM-02** | Feasibility Score | Compute transparent 0–100 score based on budget margin, timeline slack, and unresolved issues | F-05 | Score formula documented, deterministic, and reproducible |
| **PM-03** | Risk & Contingency Planning | Dedicated risk register with likelihood, impact, and fallback actions | F-03, F-04 | Contingency items linked to plan version and reviewable on dashboard |
| **PM-04** | Multi-Plan Comparison | Compare distinct plan alternatives side-by-side (not just sequential versions) | F-06 | Diff view highlights budget, schedule, and risk differences |
| **PM-05** | Actual vs. Estimated Expenses | Track real vendor quotes and actual spend against planned `budget_items` | F-04 | Variance calculated deterministically; `verified_quote` distinguished from estimates |

#### Post-MVP Priority 2 (**Planned – Phase 7B**)
| ID | Feature | Purpose | Dependencies | Acceptance Criteria (High-Level) |
|---|---|---|---|---|
| **PM-06** | PDF Export | Generate downloadable formatted event brief, budget, and schedule PDF | F-04, F-07 | Export accurately reflects selected plan version and verification badge |
| **PM-07** | Email Notifications | Send task assignments, deadline reminders, and team invites via email | F-08, SMTP/Email provider (TBD) | Emails sent asynchronously with delivery failure logging |
| **PM-08** | Weather Integration | Fetch forecast alerts for outdoor/date-specific events | F-02, Weather API (TBD) | Graceful fallback when weather service is unavailable or event is >14 days out |
| **PM-09** | Vendor Management | Directory of vendors, quotes, contacts, and deliverables linked to budget/tasks | F-04, PM-05 | Verified vendor quotes update budget `price_source` cleanly |
| **PM-10** | Plan Tiers (Economical / Balanced / Premium) | Generate 3 budget-strategy variants for comparison | F-03, PM-04 | Each tier respects user constraints or explicitly flags budget shortfall |
| **PM-11** | Calendar Integration | Export `.ics` feeds or sync schedule items to external calendars | F-04 | Valid RFC 5545 `.ics` export with accurate timezone metadata |

---

## 5. Architecture, API Design, Data Flow & Security (**Proposed**)

### 5.1 Layered Application Architecture

```text
┌─────────────────────────────────────────────────────────────────────────┐
│ 1. Presentation Layer (Browser)                                         │
│    HTML5 Templates (Jinja2) + Modular CSS + Vanilla JS + Chart.js       │
└───────────────────────────────┬─────────────────────────────────────────┘
                                │ HTTPS (HTML Forms / REST + JSON)
┌───────────────────────────────▼─────────────────────────────────────────┐
│ 2. Web / API Layer (Flask Blueprints)                                   │
│    Auth & Session Middleware │ RBAC Guards │ Pydantic Request Parsing   │
└───────────────────────────────┬─────────────────────────────────────────┘
                                │
┌───────────────────────────────▼─────────────────────────────────────────┐
│ 3. Domain & Service Layer                                               │
│    EventService │ PlanService │ OrgService │ ValidationEngine (Rules)   │
│    AgentOrchestrator (Mastermind → Workhorse → Devil's Advocate Loop)   │
└──────────────┬─────────────────────────────────────────┬────────────────┘
               │                                         │
┌──────────────▼──────────────────┐      ┌───────────────▼────────────────┐
│ 4. AI Integration Layer         │      │ 5. Data Access Layer           │
│    Provider-Independent Adapter │      │    SQLAlchemy ORM + Alembic    │
│    Prompt Templates + Retries   │      │    Transactional Unit-of-Work  │
└──────────────┬──────────────────┘      └───────────────┬────────────────┘
               │ HTTPS (External LLM API)                │ TCP/TLS
               ▼                                         ▼
       [External AI Provider]                      [PostgreSQL DB]
```

**Layer Responsibilities:**
- **Presentation Layer:** Server-rendered HTML views enhanced with lightweight Vanilla JS for REST interactions, Chart.js rendering, polling AI run progress, and form validation feedback.
- **Web / API Layer:** Route handling, CSRF/session/auth checks, RBAC enforcement, request deserialization via Pydantic, and standardized JSON responses (`{ "data": ..., "meta": ... }` / `{ "error": { "code": ..., "message": ..., "details": ... } }`).
- **Domain & Service Layer:** Business workflows, transactional boundaries, deterministic calculations/rule checks (`ValidationEngine`), and the bounded 3-agent correction orchestrator.
- **AI Integration Layer:** Abstract `AIProvider` interface, concrete provider implementation(s), strict JSON schema enforcement, token/timeout/retry management, and structured logging.
- **Data Access Layer:** SQLAlchemy models, relational constraints, optimistic locking/version checks, and Flask-Migrate schema evolutions.

### 5.2 Proposed REST API Endpoints (`/api/v1`)

| Domain | Method & Path | Purpose | Auth / Role |
|---|---|---|---|
| **System** | `GET /api/v1/health` | Liveness & DB connectivity check | Public (minimal output) |
| **Auth** | `POST /api/v1/auth/register` | Create user account | Public |
| **Auth** | `POST /api/v1/auth/login` | Authenticate & establish session | Public |
| **Auth** | `POST /api/v1/auth/logout` | Terminate session | Authenticated |
| **Auth** | `GET /api/v1/auth/me` · `PATCH /api/v1/auth/me` | View / update profile | Authenticated |
| **Orgs** | `POST /api/v1/orgs` · `GET /api/v1/orgs` | Create / list user's organizations | Authenticated |
| **Orgs** | `GET /api/v1/orgs/<org_id>/members` · `POST` · `PATCH` · `DELETE` | Manage members & roles | Org `Owner` / `Admin` (view: `Member`) |
| **Events** | `GET /api/events` (`GET /api/v1/events`) · `POST /api/events` (`POST /api/v1/events`) | List owned events / create personal event (**Implemented Phase 2**) | Authenticated owner (Org RBAC in Phase 6) |
| **Events** | `GET /api/events/<id>` · `PUT/PATCH /api/events/<id>` · `DELETE /api/events/<id>` (and `/api/v1/events/<id>`) | View / edit / delete owned event (**Implemented Phase 2**) | Event Owner (Org RBAC in Phase 6) |
| **AI Runs** | `POST /api/v1/events/<event_id>/generate` | Trigger 3-agent plan generation | Event Editor (`Owner`/`Admin`) |
| **AI Runs** | `GET /api/v1/agent-runs/<run_id>` | Poll run status, attempts & agent logs | Event Viewer |
| **Plans** | `GET /api/v1/events/<event_id>/plans` | List all plan versions for event | Event Viewer |
| **Plans** | `GET /api/v1/plans/<plan_id>` | Retrieve full plan (schedule, budget, tasks, issues) | Event Viewer |
| **Plans** | `GET /api/v1/plans/compare?base=<id>&target=<id>` | Compare two plan versions | Event Viewer |
| **Plans** | `POST /api/v1/plans/<plan_id>/validate` | Re-run deterministic validation after manual edits | Event Editor |
| **Plans** | `POST /api/v1/plans/<plan_id>/approve` | Approve plan (blocked if unresolved critical issues exist) | Event Owner / Org `Admin`/`Owner` |
| **Items** | `PATCH/POST/DELETE /api/v1/plans/<plan_id>/schedule-items/...` | Manage schedule items | Event Editor |
| **Items** | `PATCH/POST/DELETE /api/v1/plans/<plan_id>/budget-items/...` | Manage budget items | Event Editor |
| **Items** | `PATCH/POST/DELETE /api/v1/plans/<plan_id>/tasks/...` | Manage & assign checklist tasks | Event Editor / Assigned Member (status) |
| **Issues** | `PATCH /api/v1/review-issues/<issue_id>` | Acknowledge / resolve / waive non-critical issue | Event Editor |

### 5.3 Security Architecture (**Proposed**)
- **Password Storage:** Adaptive salted hashing (Argon2id or bcrypt via `werkzeug.security` / `passlib`).
- **Session & Transport Security:** `HTTPOnly`, `Secure` (in production), `SameSite=Lax` session cookies; HTTPS enforced in cloud deployment; CSRF protection on state-changing browser forms/API requests.
- **Authorization (RBAC):** Server-side ownership and organization role verification on every single resource query (preventing IDOR).
- **Input & Prompt Safety:** Strict Pydantic validation on all user inputs; user-provided free text (`preferences`, `description`) is isolated in structured user message fields and treated as untrusted data—never concatenated into system instructions.
- **Auditability & Secret Hygiene:** Secrets loaded solely from environment variables; API keys and PII masked in `agent_logs` and application logs.

---

## 6. Database Design (**Proposed – Not Implemented**)

### 6.1 Design Rules (**Confirmed**)
- Use `NUMERIC(12, 2)` (never float) for all monetary amounts.
- Use `TIMESTAMPTZ` (timezone-aware UTC timestamps) across all tables.
- Use `JSONB` for structured agent outputs, inputs, and review metadata while keeping core entities (`events`, `event_plans`, `schedule_items`, `budget_items`, `tasks`, `review_issues`) in normalized relational tables.
- Support both personal (`owner_user_id`) and organization-owned (`organization_id`) events, with a database `CHECK` constraint guaranteeing mutual exclusivity.
- Enforce RBAC and multi-version plan tracking (`version_number` + `is_active` / `status`).

### 6.2 Mermaid Entity-Relationship Diagram (**Proposed**)

```mermaid
erDiagram
    users ||--o{ organization_members : "belongs_to"
    organizations ||--o{ organization_members : "has_members"
    users ||--o{ events : "owns_personal"
    organizations ||--o{ events : "owns_org"
    events ||--o{ event_plans : "has_versions"
    events ||--o{ agent_runs : "triggers"
    agent_runs ||--o{ agent_logs : "records"
    agent_runs ||--o| event_plans : "produces"
    event_plans ||--o{ schedule_items : "contains"
    event_plans ||--o{ budget_items : "contains"
    event_plans ||--o{ tasks : "contains"
    users ||--o{ tasks : "assigned_to"
    event_plans ||--o{ review_issues : "flagged_with"
    agent_runs ||--o{ review_issues : "detected_during"
```

### 6.3 Proposed PostgreSQL Table Specifications

#### 1. `users`
| Column | Type | Constraints / Keys | Notes |
|---|---|---|---|
| `id` | `UUID` (or `BIGINT`) | `PRIMARY KEY` | Consistent ID strategy (`UUID` proposed) |
| `email` | `VARCHAR(255)` | `NOT NULL`, `UNIQUE` | Stored normalized (lowercase) |
| `password_hash` | `VARCHAR(255)` | `NOT NULL` | Salted adaptive hash |
| `full_name` | `VARCHAR(150)` | `NOT NULL` | Display name |
| `timezone` | `VARCHAR(64)` | `NOT NULL DEFAULT 'UTC'` | IANA timezone name |
| `is_active` | `BOOLEAN` | `NOT NULL DEFAULT TRUE` | Account active flag |
| `created_at` | `TIMESTAMPTZ` | `NOT NULL DEFAULT NOW()` | — |
| `updated_at` | `TIMESTAMPTZ` | `NOT NULL DEFAULT NOW()` | — |

- **Indexes:** Unique index on `LOWER(email)`.

#### 2. `organizations`
| Column | Type | Constraints / Keys | Notes |
|---|---|---|---|
| `id` | `UUID` | `PRIMARY KEY` | — |
| `name` | `VARCHAR(150)` | `NOT NULL` | Organization display name |
| `slug` | `VARCHAR(160)` | `NOT NULL`, `UNIQUE` | URL-safe identifier |
| `created_by_user_id` | `UUID` | `NOT NULL`, `FK -> users(id) ON DELETE RESTRICT` | Creator reference |
| `created_at` | `TIMESTAMPTZ` | `NOT NULL DEFAULT NOW()` | — |
| `updated_at` | `TIMESTAMPTZ` | `NOT NULL DEFAULT NOW()` | — |

- **Indexes:** Unique index on `slug`.

#### 3. `organization_members`
| Column | Type | Constraints / Keys | Notes |
|---|---|---|---|
| `id` | `UUID` | `PRIMARY KEY` | — |
| `organization_id` | `UUID` | `NOT NULL`, `FK -> organizations(id) ON DELETE CASCADE` | — |
| `user_id` | `UUID` | `NOT NULL`, `FK -> users(id) ON DELETE CASCADE` | — |
| `role` | `VARCHAR(20)` | `NOT NULL`, `CHECK (role IN ('owner', 'admin', 'member'))` | RBAC role |
| `joined_at` | `TIMESTAMPTZ` | `NOT NULL DEFAULT NOW()` | — |

- **Constraints:** `UNIQUE (organization_id, user_id)`.
- **Indexes:** Index on `(user_id, organization_id)`.
- **Business Rule:** Application/DB trigger or transaction guard must ensure an organization always retains at least one `owner`.

#### 4. `events`
| Column | Type | Constraints / Keys | Notes |
|---|---|---|---|
| `id` | `UUID` | `PRIMARY KEY` | — |
| `owner_user_id` | `UUID` | `NULL`, `FK -> users(id) ON DELETE CASCADE` | Set for personal events |
| `organization_id` | `UUID` | `NULL`, `FK -> organizations(id) ON DELETE CASCADE` | Set for org events |
| `created_by_user_id` | `UUID` | `NOT NULL`, `FK -> users(id) ON DELETE RESTRICT` | Audit author |
| `title` | `VARCHAR(200)` | `NOT NULL` | Event title |
| `event_type` | `VARCHAR(80)` | `NOT NULL` | e.g., conference, wedding, workshop |
| `start_at` | `TIMESTAMPTZ` | `NOT NULL` | Event start |
| `end_at` | `TIMESTAMPTZ` | `NOT NULL`, `CHECK (end_at > start_at)` | Event end |
| `timezone` | `VARCHAR(64)` | `NOT NULL DEFAULT 'UTC'` | Display/validation TZ |
| `guest_count` | `INTEGER` | `NOT NULL`, `CHECK (guest_count > 0)` | Expected attendees |
| `budget_total` | `NUMERIC(12, 2)` | `NOT NULL`, `CHECK (budget_total > 0)` | Total budget cap |
| `currency` | `CHAR(3)` | `NOT NULL DEFAULT 'USD'` | ISO 4217 code (default **TBD**) |
| `location` | `VARCHAR(255)` | `NOT NULL` | City/venue text |
| `preferences` | `JSONB` | `NOT NULL DEFAULT '{}'::jsonb` | Structured preferences/constraints |
| `status` | `VARCHAR(30)` | `NOT NULL DEFAULT 'draft'`, `CHECK (status IN ('draft', 'planning', 'planned', 'archived'))` | Event lifecycle |
| `created_at` | `TIMESTAMPTZ` | `NOT NULL DEFAULT NOW()` | — |
| `updated_at` | `TIMESTAMPTZ` | `NOT NULL DEFAULT NOW()` | — |

- **Critical Ownership Constraint:**
  `CHECK ((owner_user_id IS NOT NULL AND organization_id IS NULL) OR (owner_user_id IS NULL AND organization_id IS NOT NULL))`
- **Indexes:** `idx_events_owner_user_id (owner_user_id)`, `idx_events_organization_id (organization_id)`, `idx_events_start_at (start_at)`.

#### 5. `event_plans`
| Column | Type | Constraints / Keys | Notes |
|---|---|---|---|
| `id` | `UUID` | `PRIMARY KEY` | — |
| `event_id` | `UUID` | `NOT NULL`, `FK -> events(id) ON DELETE CASCADE` | Parent event |
| `agent_run_id` | `UUID` | `NULL`, `FK -> agent_runs(id) ON DELETE SET NULL` | Originating AI run |
| `version_number` | `INTEGER` | `NOT NULL`, `CHECK (version_number >= 1)` | Sequential per event |
| `status` | `VARCHAR(30)` | `NOT NULL DEFAULT 'draft'`, `CHECK (status IN ('draft', 'needs_review', 'verified', 'approved', 'superseded'))` | Never `verified` if unresolved critical issues exist |
| `is_current` | `BOOLEAN` | `NOT NULL DEFAULT FALSE` | Active version pointer |
| `strategy_summary` | `TEXT` | `NULL` | Mastermind strategy summary |
| `raw_strategy_json` | `JSONB` | `NULL` | Structured Mastermind output |
| `total_estimated_cost` | `NUMERIC(12, 2)` | `NOT NULL DEFAULT 0.00` | Deterministically summed |
| `unresolved_issue_count` | `INTEGER` | `NOT NULL DEFAULT 0` | Deterministically updated |
| `approved_by_user_id` | `UUID` | `NULL`, `FK -> users(id) ON DELETE SET NULL` | Approver audit |
| `approved_at` | `TIMESTAMPTZ` | `NULL` | Approval timestamp |
| `created_by_user_id` | `UUID` | `NOT NULL`, `FK -> users(id) ON DELETE RESTRICT` | — |
| `created_at` | `TIMESTAMPTZ` | `NOT NULL DEFAULT NOW()` | — |
| `updated_at` | `TIMESTAMPTZ` | `NOT NULL DEFAULT NOW()` | — |

- **Constraints:** `UNIQUE (event_id, version_number)`. Partial unique index `UNIQUE (event_id) WHERE is_current = TRUE`.
- **Indexes:** `idx_event_plans_event_id (event_id, version_number DESC)`.

#### 6. `schedule_items`
| Column | Type | Constraints / Keys | Notes |
|---|---|---|---|
| `id` | `UUID` | `PRIMARY KEY` | — |
| `plan_id` | `UUID` | `NOT NULL`, `FK -> event_plans(id) ON DELETE CASCADE` | — |
| `title` | `VARCHAR(200)` | `NOT NULL` | Activity title |
| `description` | `TEXT` | `NULL` | Operational notes |
| `start_at` | `TIMESTAMPTZ` | `NOT NULL` | Activity start |
| `end_at` | `TIMESTAMPTZ` | `NOT NULL`, `CHECK (end_at > start_at)` | Activity end |
| `location_area` | `VARCHAR(150)` | `NULL` | Room/zone for conflict checks |
| `item_type` | `VARCHAR(30)` | `NOT NULL DEFAULT 'activity'`, `CHECK (item_type IN ('setup', 'activity', 'break', 'teardown', 'buffer'))` | Used by rule validator |
| `required_resources` | `JSONB` | `NOT NULL DEFAULT '[]'::jsonb` | Equipment/staff list |
| `sort_order` | `INTEGER` | `NOT NULL DEFAULT 0` | Display order |
| `created_at` | `TIMESTAMPTZ` | `NOT NULL DEFAULT NOW()` | — |
| `updated_at` | `TIMESTAMPTZ` | `NOT NULL DEFAULT NOW()` | — |

- **Indexes:** `idx_schedule_items_plan_time (plan_id, start_at, end_at)`.

#### 7. `budget_items`
| Column | Type | Constraints / Keys | Notes |
|---|---|---|---|
| `id` | `UUID` | `PRIMARY KEY` | — |
| `plan_id` | `UUID` | `NOT NULL`, `FK -> event_plans(id) ON DELETE CASCADE` | — |
| `category` | `VARCHAR(80)` | `NOT NULL` | e.g., Venue, Catering, AV, Contingency |
| `item_name` | `VARCHAR(200)` | `NOT NULL` | Line item description |
| `estimated_amount` | `NUMERIC(12, 2)` | `NOT NULL`, `CHECK (estimated_amount >= 0)` | Exact money type |
| `actual_amount` | `NUMERIC(12, 2)` | `NULL`, `CHECK (actual_amount >= 0)` | Reserved for Post-MVP tracking |
| `price_source` | `VARCHAR(30)` | `NOT NULL DEFAULT 'ai_estimate'`, `CHECK (price_source IN ('verified_quote', 'reference_estimate', 'ai_estimate', 'user_input'))` | Prevents fabricated-quote confusion |
| `is_contingency` | `BOOLEAN` | `NOT NULL DEFAULT FALSE` | Emergency buffer flag |
| `notes` | `TEXT` | `NULL` | Assumptions / unit breakdown |
| `created_at` | `TIMESTAMPTZ` | `NOT NULL DEFAULT NOW()` | — |
| `updated_at` | `TIMESTAMPTZ` | `NOT NULL DEFAULT NOW()` | — |

- **Indexes:** `idx_budget_items_plan_category (plan_id, category)`.

#### 8. `tasks`
| Column | Type | Constraints / Keys | Notes |
|---|---|---|---|
| `id` | `UUID` | `PRIMARY KEY` | — |
| `plan_id` | `UUID` | `NOT NULL`, `FK -> event_plans(id) ON DELETE CASCADE` | — |
| `assigned_to_user_id` | `UUID` | `NULL`, `FK -> users(id) ON DELETE SET NULL` | Must be event owner or org member |
| `title` | `VARCHAR(200)` | `NOT NULL` | Actionable task |
| `description` | `TEXT` | `NULL` | Details & resource instructions |
| `category` | `VARCHAR(80)` | `NOT NULL DEFAULT 'general'` | Operational area |
| `priority` | `VARCHAR(20)` | `NOT NULL DEFAULT 'medium'`, `CHECK (priority IN ('critical', 'high', 'medium', 'low'))` | — |
| `status` | `VARCHAR(20)` | `NOT NULL DEFAULT 'todo'`, `CHECK (status IN ('todo', 'in_progress', 'blocked', 'done'))` | — |
| `due_at` | `TIMESTAMPTZ` | `NULL` | Deadline |
| `dependencies` | `JSONB` | `NOT NULL DEFAULT '[]'::jsonb` | Task dependency references |
| `created_at` | `TIMESTAMPTZ` | `NOT NULL DEFAULT NOW()` | — |
| `updated_at` | `TIMESTAMPTZ` | `NOT NULL DEFAULT NOW()` | — |

- **Indexes:** `idx_tasks_plan_status (plan_id, status)`, `idx_tasks_assigned_user (assigned_to_user_id)`.

#### 9. `agent_runs`
| Column | Type | Constraints / Keys | Notes |
|---|---|---|---|
| `id` | `UUID` | `PRIMARY KEY` | — |
| `event_id` | `UUID` | `NOT NULL`, `FK -> events(id) ON DELETE CASCADE` | — |
| `triggered_by_user_id` | `UUID` | `NOT NULL`, `FK -> users(id) ON DELETE RESTRICT` | — |
| `status` | `VARCHAR(30)` | `NOT NULL DEFAULT 'pending'`, `CHECK (status IN ('pending', 'running', 'completed', 'completed_with_issues', 'failed', 'cancelled'))` | Explicit terminal states |
| `max_correction_attempts` | `INTEGER` | `NOT NULL DEFAULT 3`, `CHECK (max_correction_attempts BETWEEN 1 AND 5)` | Configurable cap (default 3) |
| `correction_attempts_used` | `INTEGER` | `NOT NULL DEFAULT 0` | Actual loops run |
| `ai_provider` | `VARCHAR(50)` | `NULL` | Provider used at runtime |
| `ai_model` | `VARCHAR(100)` | `NULL` | Model used at runtime |
| `total_tokens` | `INTEGER` | `NOT NULL DEFAULT 0` | Cost/usage tracking |
| `estimated_cost_usd` | `NUMERIC(10, 6)` | `NULL` | Optional usage estimate |
| `error_message` | `TEXT` | `NULL` | Sanitized failure summary |
| `started_at` | `TIMESTAMPTZ` | `NULL` | — |
| `completed_at` | `TIMESTAMPTZ` | `NULL` | — |
| `created_at` | `TIMESTAMPTZ` | `NOT NULL DEFAULT NOW()` | — |

- **Indexes:** `idx_agent_runs_event_created (event_id, created_at DESC)`, `idx_agent_runs_status (status)`.

#### 10. `agent_logs`
| Column | Type | Constraints / Keys | Notes |
|---|---|---|---|
| `id` | `UUID` | `PRIMARY KEY` | — |
| `agent_run_id` | `UUID` | `NOT NULL`, `FK -> agent_runs(id) ON DELETE CASCADE` | — |
| `agent_role` | `VARCHAR(30)` | `NOT NULL`, `CHECK (agent_role IN ('mastermind', 'workhorse', 'devils_advocate', 'rule_validator'))` | — |
| `attempt_number` | `INTEGER` | `NOT NULL DEFAULT 0` | `0` = initial pass; `1..3` = correction passes |
| `prompt_version` | `VARCHAR(40)` | `NOT NULL` | Template version tag |
| `input_payload` | `JSONB` | `NOT NULL` | Sanitized structured input |
| `output_payload` | `JSONB` | `NULL` | Validated JSON output |
| `raw_response_excerpt` | `TEXT` | `NULL` | Truncated/redacted raw text on parse error |
| `status` | `VARCHAR(20)` | `NOT NULL`, `CHECK (status IN ('success', 'validation_error', 'api_error', 'timeout'))` | — |
| `latency_ms` | `INTEGER` | `NULL` | Execution duration |
| `prompt_tokens` | `INTEGER` | `NULL` | — |
| `completion_tokens` | `INTEGER` | `NULL` | — |
| `created_at` | `TIMESTAMPTZ` | `NOT NULL DEFAULT NOW()` | — |

- **Indexes:** `idx_agent_logs_run_created (agent_run_id, created_at ASC)`.

#### 11. `review_issues`
| Column | Type | Constraints / Keys | Notes |
|---|---|---|---|
| `id` | `UUID` | `PRIMARY KEY` | — |
| `plan_id` | `UUID` | `NOT NULL`, `FK -> event_plans(id) ON DELETE CASCADE` | — |
| `agent_run_id` | `UUID` | `NULL`, `FK -> agent_runs(id) ON DELETE SET NULL` | — |
| `source` | `VARCHAR(30)` | `NOT NULL`, `CHECK (source IN ('rule_validator', 'devils_advocate', 'manual'))` | Origin of issue |
| `category` | `VARCHAR(40)` | `NOT NULL`, `CHECK (category IN ('budget', 'schedule', 'capacity', 'resource', 'safety', 'completeness', 'other'))` | — |
| `severity` | `VARCHAR(20)` | `NOT NULL`, `CHECK (severity IN ('critical', 'warning', 'info'))` | `critical` blocks `verified` |
| `code` | `VARCHAR(60)` | `NULL` | Deterministic rule code (e.g., `BUDGET_EXCEEDED`) |
| `title` | `VARCHAR(200)` | `NOT NULL` | Short summary |
| `description` | `TEXT` | `NOT NULL` | Detailed explanation |
| `suggested_fix` | `TEXT` | `NULL` | Actionable remediation |
| `target_entity_type` | `VARCHAR(30)` | `NULL` | `schedule_item`, `budget_item`, `task`, `plan` |
| `target_entity_ref` | `VARCHAR(100)` | `NULL` | Optional item ID/ref |
| `status` | `VARCHAR(20)` | `NOT NULL DEFAULT 'open'`, `CHECK (status IN ('open', 'fixed', 'acknowledged', 'waived'))` | Only non-critical can be waived |
| `resolved_at` | `TIMESTAMPTZ` | `NULL` | — |
| `created_at` | `TIMESTAMPTZ` | `NOT NULL DEFAULT NOW()` | — |

- **Indexes:** `idx_review_issues_plan_status (plan_id, status, severity)`.

---

## 7. AI Architecture (**Proposed** + **Confirmed Constraints**)

### 7.1 Provider-Independent AI Adapter
All AI calls pass through an abstract Python interface (`BaseAIAdapter`) so the application never couples domain logic to a single vendor SDK:

```python
# Conceptual Interface (Planning Blueprint Only — Not Implemented)
class BaseAIAdapter(Protocol):
    def generate_structured(
        self,
        *,
        system_prompt: str,
        user_payload: dict,
        response_schema: type[BaseModel],
        model: str | None = None,
        temperature: float = 0.2,
        timeout_seconds: int = 45,
    ) -> AIResponse: ...
```

**Provider Selection Criteria (for DEC-01 / DEC-02):**
1. Reliable structured JSON / schema-constrained output support.
2. Predictable latency (< 30s per agent turn) and sufficient context window for multi-turn correction context.
3. Transparent token pricing and rate-limit headers (`Retry-After`).
4. Strong privacy/data-retention terms (no training on user event data by default).
5. Clean HTTP/OpenAI-compatible or official Python SDK support.

### 7.2 Agent Responsibilities & Structured JSON Contracts
Uncontrolled free-form chat between agents is **prohibited**. Each agent receives a versioned system prompt + structured JSON payload and returns JSON validated by Pydantic:

| Agent | Input Contract | Output Contract (`Pydantic`) | Forbidden Actions |
|---|---|---|---|
| **Mastermind** | Event parameters (`type`, `dates`, `guests`, `budget`, `location`, `preferences`) | `StrategyOutput`: `planning_phases`, `work_streams`, `key_dependencies`, `resource_categories`, `budget_allocation_targets_pct`, `mandatory_checklist_areas`, `assumptions` | Must not invent confirmed vendor quotes or bypass budget limits |
| **Workhorse** | Event parameters + `StrategyOutput` (+ `CorrectionDirectives` on retry) | `PlanDraftOutput`: `schedule_items[]`, `budget_items[]` (each tagged `price_source='ai_estimate'`), `tasks[]`, `contingency_note` | Must not drop required buffers or mark items as `verified_quote` |
| **Devil's Advocate** | Event parameters + `PlanDraftOutput` + `RuleValidationReport` | `AuditOutput`: `overall_assessment`, `issues[]` (`severity`, `category`, `description`, `suggested_fix`, `target_ref`), `requires_correction: bool` | Must not mutate plan directly or override deterministic rule failures |

### 7.3 Deterministic Backend vs. AI Separation
- **Deterministic Backend Handles:**
  - Arithmetic sums (`SUM(budget_items.estimated_amount)`), percentages, currency rounding (`Decimal` with `ROUND_HALF_UP`).
  - Date/time validity, event bounds, overlap detection (`start_a < end_b AND start_b < end_a`), setup/teardown buffer checks.
  - Guest capacity vs. budget sanity thresholds and required contingency buffer presence.
  - Final `verified` / `needs_review` status determination.
- **Pricing Integrity Rule:** The AI must **never** fabricate real-world vendor quotes. Every AI-generated cost line is explicitly tagged `price_source = 'ai_estimate'` and surfaced in the UI as an estimate requiring user verification.

### 7.4 Prompt Management, Reliability & Cost Controls
- **Prompt Versioning:** Store prompts as versioned files/constants (e.g., `mastermind_v1.txt`) and record `prompt_version` in `agent_logs`.
- **Token & Context Limits:** Trim historical logs during correction loops to pass only the current draft + active unresolved issues, preventing prompt bloat.
- **Timeouts, Retries & Rate Limits:** Per-call timeout (e.g., 45s), max 2–3 transient retries with exponential backoff + jitter on HTTP `429`/`5xx`, honoring `Retry-After`.
- **JSON Recovery:** If an LLM returns malformed JSON or fails Pydantic validation, trigger up to 1 schema-repair retry with exact validation error feedback before logging `validation_error` and failing gracefully.
- **Cost & Quota Monitoring:** Record `prompt_tokens`, `completion_tokens`, and `total_tokens` in `agent_logs` and aggregate on `agent_runs`; enforce per-user/per-org generation rate limits.
- **Failure Recovery:** An interrupted or failed `agent_runs` execution leaves any previously saved `event_plans` version untouched and surfaces a clear retry option.

---

## 8. Environment Configuration & UI/UX Specification

### 8.1 Placeholder `.env.example` (**Proposed**)
> **Security Rule:** `.env` MUST be listed in `.gitignore` and never committed to Git. `.env.example` contains placeholders only.

```dotenv
# Application Core (Required)
FLASK_ENV=development
SECRET_KEY=replace-with-strong-random-secret

# Database (Required)
DATABASE_URL=postgresql+psycopg://postgres:postgres@localhost:5432/agent_trio

# AI Integration (Groq — Confirmed in Phase 3)
AI_PROVIDER=groq
GROQ_API_KEY_1=
GROQ_API_KEY_2=
GROQ_API_KEY_3=
GROQ_MODEL=openai/gpt-oss-120b
GROQ_TIMEOUT=60
GROQ_MAX_RETRIES=3
GROQ_MAX_RETRY_WAIT=25
GROQ_MAX_COMPLETION_TOKENS=4096
GROQ_MAX_TOKENS_MASTERMIND=2400
GROQ_MAX_TOKENS_WORKHORSE=4500
GROQ_MAX_TOKENS_DEVILS_ADVOCATE=2600

# Optional / Future Background Jobs (Not required for initial synchronous MVP)
REDIS_URL=

# Observability
LOG_LEVEL=INFO
```

- **Groq Multi-Key Variables:** `GROQ_API_KEY_1` (Mastermind), `GROQ_API_KEY_2` (Workhorse), and `GROQ_API_KEY_3` (Devil's Advocate) isolate per-agent usage and billing/rate limits cleanly on the server. They are validated right before invocation (never exposed to frontend JavaScript and redacted from logs).
- **Redis (`REDIS_URL`):** Optional initially; reserved for Phase 4+/7 asynchronous worker queues if background processing is introduced later.

### 8.2 Official Brand Palette, Required Screens & UI/UX Standards

**Official Agent Trio Design System (Confirmed):**
- **Bordeaux (`#6C151E`, RGB `108, 21, 30`):** Primary actions, key headings, and primary accents.
- **Green (`#0F3D3A`, RGB `15, 61, 58`):** Navigation header/footer, secondary actions, and positive status indicators.
- **Cream (`#F5DABF`, RGB `245, 218, 191`):** Page backgrounds, highlighted sections, and subtle surfaces (paired with `#FFFFFF` cards and neutral ink tokens for readability).
- Centralized as `:root` CSS variables in `app/static/css/main.css`.

| Screen | Core Elements & User Actions | Status |
|---|---|---|
| 0. **Public Landing Page (`/`)** | Hero, About (3-agent model), Services (honest status badges), How It Works (6 steps), Contact/Footer, auth links | **Implemented (Phase 1)** |
| 1. **Login / Registration** | Accessible email/password forms, password visibility toggle, inline validation errors, clear alerts | **Implemented (Phase 1)** |
| 2. **Main Dashboard** | Event list cards, summary stats, create CTA, and delete modal live; Chart.js budget chart & AI review planned | **Event Dashboard (Phase 2) / Full Analytics (Phase 5)** |
| 3. **Event Creation / Details** | Structured form (name, type, date, start/end or duration, TZ, guests, budget, currency, location, description), edit, confirmed delete & integrated AI Planning Studio | **Implemented (Phase 2 & Phase 3)** (Org ownership in Phase 6) |
| 4. **AI Planning Studio & Progress** | Integrated on `/events/<id>`: three-agent status pipeline, manual trigger with duplicate prevention, live loading/failure/retry banners, versioned plan tabs, schedule/budget (`AI Estimate`)/checklist/review views | **Implemented (Phase 3)** (Async worker / Chart.js / Phase 4 correction loop planned) |
| 5. **Agent Execution History** | Execution History tab & `GET /api/events/<id>/ai/runs` + `/runs/<run_id>` auditing runs, stages, tokens, key slots, and error details | **Implemented (Phase 3)** |
| 6. **Schedule View** | Chronological timeline sorted by `start_at`, item-type badges (`setup`, `activity`, `break`, `teardown`), conflict highlights, inline add/edit/delete | **Planned (Phase 5)** |
| 7. **Budget View** | Category-grouped table (`NUMERIC` precision), Chart.js doughnut/bar visualization, `price_source` badges (`AI Estimate` vs. `Verified Quote`), contingency buffer indicator, total vs. cap bar | **Planned (Phase 5)** |
| 8. **Checklist / Tasks View** | Filterable task list by status/priority/assignee, deadline badges, member assignment dropdown (org events), status toggles | **Planned (Phase 5–6)** |
| 9. **Review & Risk Report** | List of `review_issues` grouped by severity (`critical`, `warning`, `info`), source (`Rule Validator` vs. `Devil's Advocate`), suggested fixes, resolve/acknowledge controls | **Planned (Phase 5)** |
| 10. **Team Management** | Organization switcher, create org, invite/add member, role management (`Owner`/`Admin`/`Member`), remove member with confirmation | **Planned (Phase 6)** |
| 11. **Profile & Settings** | Update display name, timezone, password change; org membership view planned in Phase 6 | **Implemented (Phase 1)** |

**UI/UX Design Principles:**
- **Responsive Design:** Mobile-first grid/flexbox layouts usable on phones, tablets, and desktops.
- **Typography, Spacing & Accessibility:** Consistent typographic scale, 8px spacing rhythm, WCAG AA contrast, explicit `<label>` elements, keyboard focus rings, ARIA live regions for AI progress and alerts.
- **State Handling:** Every screen must explicitly implement **Loading**, **Empty**, **Error**, and **Success** states.
- **Safety & Restraint:** Destructive actions (delete event, remove org member, overwrite active plan) require explicit confirmation dialogs. Avoid unnecessary animations and heavy third-party JS dependencies.

---

## 9. Edge Cases, Error Handling & Test Case Mapping (**Proposed – Not Yet Implemented or Tested**)

> **Important:** None of the scenarios below are currently implemented or tested. Each row defines the planned handling and required test coverage.

### 9.1 Input Validation Edge Cases
| ID | Scenario | Cause | Expected Behaviour | Prevention / Validation | Recovery / User Message | Test Case |
|---|---|---|---|---|---|---|
| **EC-IN-01** | Missing or malformed required fields | Incomplete form or malformed API JSON | Reject with HTTP `400`/`422` before DB/AI call | Pydantic schema + HTML5 form validation | Field-specific message (e.g., *"Event title and location are required."*) | `TC-IN-01` |
| **EC-IN-02** | Past event date or `end_at <= start_at` | User picks past date or inverted times | Reject creation/update | Validator checks `start_at > now(tz)` and `end_at > start_at` | *"Event start date must be in the future and end time must follow start time."* | `TC-IN-02` |
| **EC-IN-03** | Zero or negative budget / guest count | User enters `0` or negative number | Reject input | DB `CHECK (> 0)` + Pydantic `gt=0` | *"Budget and guest count must be greater than zero."* | `TC-IN-03` |
| **EC-IN-04** | Extreme guest count (e.g., 1,000,000) | Typo or unrealistic input | Warn or enforce configurable upper bound | Pydantic `le=MAX_GUESTS` (e.g., 100,000) or confirm prompt | *"Guest count exceeds supported limit; verify value or contact admin."* | `TC-IN-04` |
| **EC-IN-05** | Unrealistically low budget per guest | E.g., \$50 for 500 guests | Allow saving event, flag `critical` feasibility issue in validation | Deterministic min-per-guest heuristic warning/issue | *"Budget per guest is critically low; review scope or increase budget."* | `TC-IN-05` |
| **EC-IN-06** | Invalid duration (e.g., 5-minute conference or 90-day party) | Typo in date/time range | Flag validation warning or reject out-of-bounds duration | Duration sanity bounds per event type / confirmation | *"Event duration appears unusually short/long; please confirm."* | `TC-IN-06` |

### 9.2 Budget Edge Cases
| ID | Scenario | Cause | Expected Behaviour | Prevention / Validation | Recovery / User Message | Test Case |
|---|---|---|---|---|---|---|
| **EC-BG-01** | Overspending (`sum(items) > budget_total`) | AI or manual edits exceed cap | Flag `critical` `BUDGET_EXCEEDED` issue; block `verified` status | Deterministic sum check using `Decimal` | *"Estimated total exceeds event budget by X. Adjust items or budget."* | `TC-BG-01` |
| **EC-BG-02** | Incorrect AI category totals | LLM miscalculates subtotals | Ignore AI-claimed totals; compute totals strictly in Python | Backend ignores LLM summary sum and sums line items | Silent deterministic recomputation + audit note | `TC-BG-02` |
| **EC-BG-03** | Missing emergency/contingency buffer | Workhorse omits contingency line | Flag `warning`/`critical` issue (`MISSING_CONTINGENCY`) | Rule check requires `is_contingency=True` (>= 5–10% recommended) | Trigger correction loop or warn: *"No emergency buffer allocated."* | `TC-BG-03` |
| **EC-BG-04** | Changing food/catering costs on guest edit | User updates `guest_count` after plan exists | Flag stale plan (`NEEDS_REVALIDATION`) | Detect `event.guest_count` change vs. plan snapshot | *"Guest count changed; re-validate or regenerate budget."* | `TC-BG-04` |
| **EC-BG-05** | Unavailable vendor prices | No real vendor quote exists | Label all AI figures as `ai_estimate` | Enum constraint on `price_source`; UI disclaimer | Display badge: *"AI Estimate — verify with vendors."* | `TC-BG-05` |
| **EC-BG-06** | Currency floating-point rounding drift | Binary float arithmetic errors | Zero precision loss | `NUMERIC(12, 2)` in PostgreSQL + Python `Decimal` | Exact 2-decimal totals | `TC-BG-06` |

### 9.3 Schedule Edge Cases
| ID | Scenario | Cause | Expected Behaviour | Prevention / Validation | Recovery / User Message | Test Case |
|---|---|---|---|---|---|---|
| **EC-SC-01** | Overlapping schedule items (same area/global) | AI schedules two main sessions simultaneously | Flag `critical` `SCHEDULE_OVERLAP` issue | Interval overlap check in `ValidationEngine` | Trigger correction loop or highlight conflicting slots | `TC-SC-01` |
| **EC-SC-02** | Activity outside event `start_at`..`end_at` | Timezone or day-boundary mistake | Flag `critical` `OUT_OF_EVENT_BOUNDS` issue | Boundary check against event window | *"Schedule item falls outside event dates."* | `TC-SC-02` |
| **EC-SC-03** | Missing breaks in long events (> 4 hours) | Continuous back-to-back sessions | Flag `warning` `MISSING_BREAK` | Duration/gap heuristic check | *"Consider adding meal or rest breaks for events over 4 hours."* | `TC-SC-03` |
| **EC-SC-04** | Insufficient setup/teardown time | First activity starts at exact `event.start_at` with no setup | Flag `warning` `INSUFFICIENT_SETUP` | Check for `setup`/`teardown` items | *"No setup or teardown buffer scheduled."* | `TC-SC-04` |
| **EC-SC-05** | Resource conflict across parallel tracks | Same room or AV equipment double-booked | Flag `critical` `RESOURCE_CONFLICT` | Compare `location_area` and `required_resources` on overlapping intervals | *"Resource/room conflict detected between items X and Y."* | `TC-SC-05` |

### 9.4 AI & Multi-Agent Edge Cases
| ID | Scenario | Cause | Expected Behaviour | Prevention / Validation | Recovery / User Message | Test Case |
|---|---|---|---|---|---|---|
| **EC-AI-01** | Invalid JSON from AI | Model outputs markdown prose or truncated JSON | Retry once with schema repair instruction; fail run cleanly if still invalid | Strict Pydantic parsing + JSON extraction | *"AI returned an invalid plan format. Please retry."* | `TC-AI-01` |
| **EC-AI-02** | Valid JSON but missing required fields | Schema drift or partial output | Pydantic `ValidationError` caught; retry/fail cleanly | Required Pydantic fields without unsafe defaults | Logged in `agent_logs` (`validation_error`); retry option shown | `TC-AI-02` |
| **EC-AI-03** | Hallucinated "verified" vendor prices | Prompt instructs otherwise but LLM claims real quote | Backend strips/overrides `price_source` to `ai_estimate` | Backend enforces `price_source='ai_estimate'` on AI output | Disclose estimates clearly in UI | `TC-AI-03` |
| **EC-AI-04** | Repeated identical corrections / infinite loop | Workhorse ignores Devil's Advocate feedback | Hard stop at `max_correction_attempts` (3) | Loop counter + issue-hash comparison | Save latest plan as `needs_review` with open `review_issues` | `TC-AI-04` |
| **EC-AI-05** | Contradictory responses between agents | Devil's Advocate flags issue Workhorse cannot satisfy within budget | Stop at max attempts; never auto-mark `verified` | Final deterministic validation gate | *"Plan generated with unresolved issues requiring manual review."* | `TC-AI-05` |
| **EC-AI-06** | Provider timeout | Slow upstream API response | Abort request at timeout; mark `agent_runs.status='failed'` | Per-call `timeout_seconds` | *"AI service timed out. Existing plans were not affected."* | `TC-AI-06` |
| **EC-AI-07** | Rate limit (`429`) or quota exhaustion | Traffic spike or depleted API credits | Exponential backoff for transient `429`; fail immediately on quota exhaustion | `Retry-After` respect + circuit breaker | *"AI capacity temporarily limited; try again shortly."* | `TC-AI-07` |
| **EC-AI-08** | Context / token limit exceeded | Large event + 3 long correction payloads | Truncate non-essential history; summarize active issues | Token budget estimator before request | Compact retry context; log error if unrecoverable | `TC-AI-08` |
| **EC-AI-09** | Partial failure (Mastermind succeeds, Workhorse fails) | Mid-pipeline API outage | Persist `agent_logs` for Mastermind; do not create broken `event_plans` row | Atomic plan creation only after full draft + validation | User sees failed run in history and can re-trigger | `TC-AI-09` |

### 9.5 Backend & Database Edge Cases
| ID | Scenario | Cause | Expected Behaviour | Prevention / Validation | Recovery / User Message | Test Case |
|---|---|---|---|---|---|---|
| **EC-DB-01** | PostgreSQL connection failure | DB restart or network blip | Return `503 Service Unavailable`; healthcheck reports `degraded` | Connection pooling (`pool_pre_ping=True`) | *"Service temporarily unavailable. Please try again."* | `TC-DB-01` |
| **EC-DB-02** | Duplicate generate/submit requests | User double-clicks "Generate Plan" | Prevent parallel duplicate `agent_runs` for same event | Check active `running` run or idempotency key | Return existing active `run_id` (`409` or `202`) | `TC-DB-02` |
| **EC-DB-03** | Concurrent updates to same plan/event | Two tabs or two teammates edit simultaneously | Detect stale `updated_at`/version and reject overwrite | Optimistic locking (`version` / `updated_at` check) | *"This plan was updated by another user. Refresh to view changes."* (`409`) | `TC-DB-03` |
| **EC-DB-04** | Interrupted generation (server restart) | Process killed mid-run | Mark stale `running` jobs as `failed` on startup/timeout | Startup sweep or heartbeat timeout | Allow clean re-run | `TC-DB-04` |
| **EC-DB-05** | Failed multi-table transaction | Error saving `budget_items` after `event_plans` insert | Roll back entire transaction | SQLAlchemy `session.begin()` atomic transaction | No orphan partial plans | `TC-DB-05` |
| **EC-DB-06** | Invalid foreign key reference | Request references deleted user/task/event | Return `404` or `400` cleanly without `500` traceback | Pre-check entity existence + catch `IntegrityError` | *"Referenced resource was not found."* | `TC-DB-06` |

### 9.6 Team & Permission Edge Cases
| ID | Scenario | Cause | Expected Behaviour | Prevention / Validation | Recovery / User Message | Test Case |
|---|---|---|---|---|---|---|
| **EC-TM-01** | Unauthorized access (IDOR) | User A requests User B's event ID | Return `403` or `404` | Scope every DB query by authenticated user/org membership | *"You do not have permission to access this resource."* | `TC-TM-01` |
| **EC-TM-02** | Removed member attempts action | Member removed while holding open session | Immediate denial on next request | Re-verify `organization_members` on every request (not cached in cookie) | Redirect/HTTP `403` | `TC-TM-02` |
| **EC-TM-03** | Simultaneous edits by teammates | Two org members edit schedule/tasks | Optimistic concurrency prevents silent overwrite | `409 Conflict` with latest version metadata | Prompt user to reload latest items | `TC-TM-03` |
| **EC-TM-04** | Last Owner attempts to leave/demote | Org would become ownerless | Block operation | Check count of `role='owner'` > 1 before leave/demote/delete | *"Assign another Owner before leaving or changing role."* | `TC-TM-04` |
| **EC-TM-05** | `Member` tries to delete event or manage users | Insufficient RBAC privilege | Reject with `403 Forbidden` | Role decorator checks (`owner`/`admin` required) | *"Only Admins or Owners can perform this action."* | `TC-TM-05` |

### 9.7 Deployment & Operations Edge Cases
| ID | Scenario | Cause | Expected Behaviour | Prevention / Validation | Recovery / User Message | Test Case |
|---|---|---|---|---|---|---|
| **EC-DP-01** | Container/app restart | Cloud deploy or OOM | Clean startup, healthcheck passes, no leaked secrets | Graceful SIGTERM handling + stateless app | Auto-recovery via platform orchestrator | `TC-DP-01` |
| **EC-DP-02** | Missing required env vars (`SECRET_KEY`, `DATABASE_URL`) | Misconfigured deployment | Fail fast at startup with explicit log error (no insecure default secret in prod) | Startup config validator (`Config.validate()`) | Process exits non-zero with clear var name | `TC-DP-02` |
| **EC-DP-03** | Invalid AI credentials at runtime | Expired or wrong `AI_API_KEY` | Fail AI run cleanly with sanitized message; never leak key in logs/UI | Redact secrets in logger filter; catch `401`/`403` from AI adapter | *"AI service authentication failed. Contact administrator."* | `TC-DP-03` |
| **EC-DP-04** | Worker / background task failure (if Redis enabled) | Worker crash | Job marked `failed`; UI stops polling and shows retry | Dead-letter / exception wrapper | *"Background task failed; please retry."* | `TC-DP-04` |
| **EC-DP-05** | Unavailable external services (AI / Weather) | Outage outside our infra | Core CRUD, manual editing, and dashboard continue working | Decouple CRUD from external calls + circuit breaker | Degraded banner; manual planning unaffected | `TC-DP-05` |

---

## 10. Testing Strategy & Test Matrix (**Proposed**)

### 10.1 Testing Layers
1. **Unit Tests (`pytest`):** Deterministic `ValidationEngine` rules, `Decimal` budget math, schedule overlap algorithms, Pydantic schema validation, RBAC policy functions.
2. **API Tests (`pytest` + Flask test client):** All `/api/v1/*` endpoints, status codes, auth redirects, error payloads, CSRF/validation failures.
3. **Database Integration Tests:** PostgreSQL constraints (mutual-exclusivity ownership `CHECK`, `UNIQUE` constraints, cascades, Alembic migration up/down).
4. **AI Validation & Workflow Tests (Mocked AI):** Deterministic mock `AIAdapter` fixtures simulating valid runs, malformed JSON, repeated Devil's Advocate loops hitting max 3 attempts, and unresolved critical issues blocking `verified` status. **Zero paid API calls required in CI.**
5. **End-to-End Tests:** Critical user flows (register → create event → mocked generate → inspect dashboard → manual edit → approve).
6. **Security Tests:** IDOR cross-user access attempts, role escalation (`Member` → `Admin`), password hashing verification, SQL injection / XSS payload handling.
7. **Deployment & Smoke Tests:** Env-var validation check, `/api/v1/health` check, fresh migration boot test.

### 10.2 Core Test Matrix (Planned)

| Test ID | Scenario | Input | Expected Result | Priority | Status |
|---|---|---|---|---|---|
| `TC-AUTH-01` | User registration & password hash | Valid email + strong password | `201 Created`; password stored hashed, never plaintext | Critical | Planned |
| `TC-EV-01` | Ownership exclusivity DB check | Event with both `owner_user_id` & `organization_id` | DB rejects insert with `IntegrityError` | Critical | Planned |
| `TC-IN-02` | Past event date rejection | `start_at` in past | `400/422` validation error | High | Planned |
| `TC-BG-01` | Deterministic overspend check | Budget items sum > `budget_total` | `BUDGET_EXCEEDED` critical issue created | Critical | Planned |
| `TC-SC-01` | Schedule overlap detection | Two overlapping items in same area | `SCHEDULE_OVERLAP` critical issue created | Critical | Planned |
| `TC-AI-01` | Malformed AI JSON handling | Mock AI returns non-JSON text | 1 schema retry; clean `failed` run if still invalid; DB intact | High | Planned |
| `TC-AI-04` | Max 3 correction loops cap | Mock Devil's Advocate always returns critical issue | Stops after 3 correction attempts; plan saved as `needs_review` | Critical | Planned |
| `TC-PL-01` | Approval blocked by open critical issue | `POST /approve` with open `critical` issue | Rejected (`409`); status never becomes `verified`/`approved` | Critical | Planned |
| `TC-TM-01` | Cross-user IDOR prevention | User B requests User A's personal event | `403` or `404` returned | Critical | Planned |
| `TC-TM-04` | Last org owner departure block | Only `Owner` tries to leave org | `409 Conflict` / blocked | High | Planned |
| `TC-DP-02` | Missing production `SECRET_KEY` | Boot Flask with `FLASK_ENV=production` & empty key | App fails fast on startup with explicit error | High | Planned |

---

## 11. Team Roles, Collaboration & Development Phases

### 11.1 Functional Roles & Small-Team Mapping (3–5 Members)
*(No team member names are assigned here; map real members to roles during kickoff.)*

| Role | Core Responsibilities |
|---|---|
| **Backend Engineer** | Flask app factory, REST blueprints, auth/RBAC, service layer, `ValidationEngine`, error handling |
| **Database Engineer** | SQLAlchemy models, PostgreSQL constraints/indexes, Flask-Migrate migrations, query optimization |
| **AI / Prompt Engineer** | `BaseAIAdapter`, concrete provider driver, Pydantic agent contracts, prompt templates, orchestration loop |
| **Frontend / UI Engineer** | Jinja2 templates, responsive CSS, Vanilla JS API client, Chart.js dashboards, accessibility & UI states |
| **QA / Testing & Deployment Engineer** | Pytest suites, mocked AI fixtures, security/edge-case tests, CI pipeline, `.env` & cloud deployment |

- **3-Person Team:** (1) Backend + Database, (2) AI Engineer + Backend Orchestration, (3) Frontend + QA/Deployment.
- **4-Person Team:** (1) Backend + DB, (2) AI Engineer, (3) Frontend, (4) QA + Deployment + shared API testing.
- **5-Person Team:** One dedicated owner per role above.

### 11.2 Team Coordination Rules
1. **Contract-First Development:** Freeze DB schema (`Section 6`), REST API shapes (`Section 5.2`), and AI JSON contracts (`Section 7.2`) before parallel coding.
2. **Git Workflow:** Never commit directly to `main`. Use short-lived feature branches (`feat/<scope>`, `fix/<scope>`, `docs/<scope>`) and require at least one peer PR review.
3. **CI / Testing Gate:** Every PR must pass `pytest` (using mocked AI responses) and migration checks before merge.
4. **Documentation Synchronization Rule:** Every meaningful code, schema, API, or scope change must update `docs/PROJECT_PLAN.md`, `docs/TASK_TRACKER.md`, and `docs/CHANGELOG.md` in the same PR.

### 11.3 Development Phases (Phases 0–8)

| Phase | Name | Objectives | Key Dependencies | Deliverables | Acceptance Criteria | Testing Requirements |
|---|---|---|---|---|---|---|
| **0** | Documentation & Requirements | Establish single-source blueprint, task tracker, changelog; capture pending decisions | Stakeholder input for DEC-01..05 | Complete `PROJECT_PLAN.md`, `TASK_TRACKER.md`, `CHANGELOG.md` | All specs consistent; **Confirmed/Proposed/TBD** labeled | Documentation cross-check & path verification |
| **1** | Foundation, DB, Migrations & Auth | Bootstrap repo, Flask app, PostgreSQL, Flask-Migrate, User auth & profile | Phase 0 | Repo skeleton, `.gitignore`, `.env.example`, `users` migration, Auth endpoints/UI | Users can register, login, logout, update profile securely | Unit + API + DB migration + auth security tests |
| **2** | Event Management & REST APIs | Implement personal event CRUD & core REST conventions | Phase 1 | `events` model/migration, `/api/v1/events` CRUD, basic event UI | Authenticated users create/view/edit/delete own events | API CRUD + input edge-case + IDOR tests |
| **3** | AI Integration & Three-Agent Workflow | Build provider-independent adapter, prompts, and 3-agent orchestrator | Phase 2, DEC-01/02 | `BaseAIAdapter`, concrete provider, Pydantic contracts, `agent_runs`/`agent_logs` | Orchestrator runs Mastermind → Workhorse → Devil's Advocate end-to-end | Mocked AI workflow, JSON parse failure, timeout/retry tests |
| **4** | Rule-Based Validation & Correction Loop | Enforce deterministic math/schedule/capacity checks & max-3 correction loop | Phase 3 | `ValidationEngine`, `event_plans`/`schedule_items`/`budget_items`/`tasks`/`review_issues`, versioning | Plans blocked from `verified` if critical issues open; loop stops at ≤ 3 | Exhaustive rule unit tests, Decimal math, loop-cap tests |
| **5** | Frontend & Dashboard | Build all MVP screens, Chart.js charts, manual item editing, version diff | Phases 2, 4 | Responsive UI templates, JS client, Chart.js views, all UI states | All 11 core screens functional, accessible, responsive | E2E UI flow tests + accessibility/state checks |
| **6** | Team Collaboration & Permissions | Add organizations, memberships, RBAC (`Owner`/`Admin`/`Member`), task assignment | Phases 1, 2, 5 | `organizations` & `organization_members`, org UI, RBAC guards | Ownership exclusivity enforced; all role boundaries verified | RBAC matrix, last-owner block, concurrent edit tests |
| **7** | Advanced Features (Post-MVP) | Deliver Priority 1 (What-if, feasibility, risks, comparison, actuals) then Priority 2 | Phase 6 (MVP complete) | Post-MVP modules separated cleanly behind feature milestones | MVP stability unaffected; each feature meets Section 4.2 criteria | Feature-specific unit, API, and integration tests |
| **8** | Testing, Security & Cloud Deployment | Full regression, security hardening, production config & cloud launch | Phases 6 (for MVP launch) / 7, DEC-03 | Security audit report, CI/CD workflow, production runbook, live healthcheck | Zero critical defects; env validation, backups, and monitoring active | Full Pytest suite, security tests, smoke test on cloud |

---

## 12. Definition of Done (DoD)

### Task-Level DoD
- Code adheres to architecture & security standards.
- Automated tests written/updated and passing (`pytest` without skipped critical assertions).
- Edge cases handled cleanly without raw stack traces.
- `docs/TASK_TRACKER.md`, `docs/CHANGELOG.md`, and (if architecture/requirements changed) `docs/PROJECT_PLAN.md` updated.

### MVP Release DoD
- All **Phase 0–6** tasks marked `Completed` and verified.
- All `Critical` and `High` test matrix scenarios pass in CI with mocked AI plus verified manual smoke test against chosen live AI provider.
- Security checks (auth, RBAC, IDOR, CSRF, secret hygiene, `.env` excluded from Git) verified.
- Cloud deployment operational with automated PostgreSQL migrations, healthcheck, and structured logs (Phase 8).
