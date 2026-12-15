# Proposed SiteSense Architecture

## Architectural style
Use a modular monolith initially: one FastAPI deployment with clear domain modules. Do not introduce microservices before there is a demonstrated scaling or team-ownership need.

## Logical layers
1. React + TypeScript frontend: Admin and Project Manager experiences, typed API client, form validation and chart presentation.
2. FastAPI API layer: authentication, role/project access checks, request validation and response serialization.
3. Domain/service layer: project setup, baseline schedule, activity progress, daily reports, expenses, budget calculations, scheduling, predictions, simulations and AI explanations.
4. Persistence: PostgreSQL + SQLAlchemy 2 + Alembic migrations. Store raw uploads separately from normalized records. Keep immutable daily-report revisions and approved baseline versions.
5. Analytics/ML: offline dataset builder and experiment pipeline; online prediction service loads a versioned artifact. MLflow tracks runs and registered models.
6. Local language model: Qwen3-1.7B through Ollama or another supported runtime for text explanation from verified backend result payloads. Optional Qwen3-VL-2B for image interpretation; not required for MVP.

## Main domain modules
- identity_access: users, roles, organizations and project assignments.
- projects: project metadata, lifecycle and approved budget.
- schedules: baseline versions, calendars, activities, dependencies and milestones.
- daily_reporting: daily report header, activity progress rows and revisions.
- resources: workforce, equipment and materials observations.
- expenses: categorized monetary expense records, receipts and cost codes.
- progress_engine: cumulative accepted quantity, weighted project progress and productivity.
- scheduling_engine: CPM forward/backward pass, float and forecast completion.
- forecasting: deterministic baseline and ML remaining-duration forecasts.
- explainability: SHAP and structured explanation payloads.
- simulation: scenario inputs, productivity response assumptions, schedule/cost recomputation.
- assistant: permission-aware retrieval of project analytics and LLM narrative generation.
- ingestion: optional initial project/schedule/history import, not mandatory daily operation.

## Data flow
Admin setup -> approved baseline/schedule -> daily report -> validation and persistence -> progress/cost calculations -> schedule engine -> ML forecast (where supported) -> risk and explanations -> dashboards and Qwen narrative.

## Persistence principles
- Project currency is explicit (ISO 4217 code) and amounts use Decimal (`Numeric(18, 2)`), not floating-point as the authoritative money representation.
- Physical quantities have units (`Numeric(18, 4)` + `unit_code`); units are stored/validated per activity.
- Dates use project timezone for UI and UTC timestamps (`DateTime(timezone=True)`) for audit events.
- Baseline schedule changes create versions; predictions record the baseline version they used.
- Daily reports and expense lines retain creator, timestamps, approval/revision status and audit metadata.
- Store raw imported files with checksums and provenance; normalized rows retain source references.

## Implemented Persistence Foundation (Milestone 1.1)
- **Central Config (`backend/config.py`, `.env.example`):** Resolves `DATABASE_URL` from environment / `.env` without hardcoded OS paths; defaults to local SQLite (`sqlite:///./sitesense.db`) and supports `postgresql+psycopg://` (`psycopg[binary]`).
- **Database & Session Layer (`backend/database.py`):** Uses SQLAlchemy 2 `DeclarativeBase`, dialect-aware engine options (`check_same_thread=False` + `PRAGMA foreign_keys=ON` for SQLite; `pool_pre_ping=True` for PostgreSQL), and `configure_database()` for isolated test databases.
- **Schema Versioning (`alembic.ini`, `alembic/`, `backend/db_migrations.py`):** Two-step additive migrations (`0001_baseline` -> `0002_m1_1_foundation`) supporting fresh DB creation, schema-verified stamping & adoption of pre-Alembic SQLite databases without data loss, and PostgreSQL dialect DDL generation.
- **Domain Validation (`backend/services/dependency_validation.py`):** Finish-to-Start dependency validation preventing self-loops, cross-project edges, and circular dependency graphs.

## Implemented Authentication, RBAC & Audit Layer (Milestone 1.2)
- **Password & Token Security (`backend/services/auth_service.py`, `backend/config.py`):** Argon2id password hashing (`pwdlib[argon2]`), timing-equalized verification on unknown emails, and `HS256` PyJWT tokens validating `exp`, `iss`, `aud`, and `sub`. Secret key comes exclusively from environment / `.env` (`JWT_SECRET_KEY`), raising on startup in production if missing or weak (`<32` chars) and falling back only to a CSPRNG per-process key in development.
- **HttpOnly Cookie Session + CSRF (`backend/api/auth.py`, `backend/dependencies.py`, `frontend/src/services/api.js`):** Login sets an `HttpOnly` JWT cookie (`sitesense_access_token`) plus a readable double-submit CSRF cookie (`sitesense_csrf_token`) verified against `X-CSRF-Token` on `POST`/`PUT`/`PATCH`/`DELETE` requests. Bearer header fallback remains available for automated non-browser clients. No tokens are stored in browser `localStorage` or `sessionStorage`.
- **Database-Backed Authorization (`backend/dependencies.py`):** Every protected request loads `User.role`, `User.is_active`, and `User.organization_id` live from the database rather than trusting JWT claims alone. `require_admin` and `verify_project_access` isolate organizations and scope Project Managers to active `ProjectAssignment` rows.
- **Controlled Initial Bootstrap & Audit (`backend/bootstrap_admin.py`, `backend/services/audit_service.py`):** One-time CLI/module bootstrap creates the first `Organization` and `ADMIN` user (refusing duplicate initial admins) and records login/logout, user management, project mutations, and assignments in `audit_events`.
- **Frontend Role-Aware Routing (`frontend/src/context/AuthContext.jsx`, `frontend/src/components/ProtectedRoute.jsx`, `frontend/src/App.jsx`, `frontend/src/layouts/Sidebar.jsx`):** Guards authenticated routes and separates Admin navigation (Overview, Projects, User Management, Project Assignments, Schedule/Budget placeholders) from Project Manager navigation (My Projects, Daily Reporting placeholder, Predictions, Insights), backed by server-side enforcement.

## Implemented Admin Project Setup, Working Calendars & Baseline Scheduling Layer (Milestone 1.3)
- **Domain Services (`backend/services/project_setup_service.py`):** Centralizes ISO 4217 currency validation, physical unit validation, IANA timezone verification, working-calendar working-day calculation (`count_working_days()`), Decimal budget allocation validation (`allocated <= approved`), atomic multi-step project creation (`create_project_with_setup()`), and immutable baseline revisioning (`create_baseline_revision()`).
- **Working Calendars & Schedule Routers (`backend/api/calendars.py`, `backend/api/schedule.py`, updated `backend/api/projects.py` & `backend/api/predictions.py`):** Exposes Admin-only setup, calendar CRUD, baseline versioning, activity CRUD, Finish-to-Start dependency validation, and read-only PM access to assigned schedules. Records active `project_baseline_id` on new prediction runs.
- **4-Step Setup Wizard & Schedule Workspace (`frontend/src/components/ProjectForm.jsx`, `frontend/src/pages/Projects.jsx`, `frontend/src/pages/ProjectDetail.jsx`, `frontend/src/pages/ScheduleManagement.jsx`):** Separates Admin project setup from daily observations and computed progress/risk outputs; PM views show assigned project schedules read-only without Admin controls.

## Implemented Daily Construction Progress Reporting & Expense Capture Layer (Milestone 2)
- **Daily Report Domain Service (`backend/services/daily_report_service.py`):** Enforces project-timezone future-date checks (`ZoneInfo` DST-safe `get_project_local_today()`), project start date bounds, single-report-per-project-per-date uniqueness, active PM assignment validation, optimistic version locking (`expected_version`), status locks (`DRAFT`/`RETURNED` editable; `SUBMITTED`/`REVIEWED` immutable to PM edits), cross-project activity guards, Decimal (`Numeric(18, 2)`) expense total computation, and audit event trails.
- **PM & Admin Daily Report Routers (`backend/api/daily_reports.py`, `backend/schemas.py`):** Exposes `/api/daily-reports*` (metadata, assigned-scoped list/detail, atomic create, update, submit/resubmit) and `/api/admin/daily-reports*` (organization-wide filterable list/inspect, review, return with mandatory note).
- **Guided PM & Admin Review UI (`frontend/src/pages/DailyReporting.jsx`, `DailyReportHistory.jsx`, `AdminDailyReports.jsx`, updated `Sidebar.jsx`, `MainLayout.jsx`, `App.jsx`):** Provides section-guided daily entry without CSV/spreadsheet uploads, report history, and organization review/return console with backend-verified expense totals.

## Suggested deployment path
Local development first, then Docker Compose for API, frontend and PostgreSQL. Keep model runtime optional and independently configurable. No Kubernetes or microservices for the first product release.
