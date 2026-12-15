# SiteSense — Project Context Summary (Redesign Baseline & Milestone 2 State)

**Product:** SiteSense — AI-Powered Construction Progress Monitoring, Budget Intelligence and Delay Forecasting Platform.  
**Last Updated:** December 15, 2026 (Milestone 2 Complete — Daily Construction Progress Reporting and Expense Capture).

---

## 1. Product Operating Model (Target Redesign)
SiteSense has two primary roles:
- **Admin:** creates/manages multiple projects, assigns project managers, configures approved budgets and baseline schedules, oversees progress, expenditure, forecasts and reports.
- **Project Manager:** sees only assigned projects (enforced on backend in Milestone 1.2) and submits concise daily reports. The manager does not upload a whole historical dataset for routine daily updates.

## 2. Target Core Workflow
1. Admin creates a project, selects its currency, sets its approved budget and baseline start/completion dates, defines work packages/activities and schedule dependencies, and assigns a manager.
2. Project Manager selects a date and records work completed for each active activity, resource availability/usage, interruptions and daily expense entries.
3. SiteSense validates and stores immutable daily observations.
4. SiteSense calculates activity and project progress, productivity, schedule variance, cost-to-date and budget forecasts server-side.
5. A scheduling engine (Finish-to-Start CPM where dependencies are available) and later validated ML models forecast remaining duration and project completion. Delay is presented in working/calendar days with the convention stated.
6. SHAP explains model contributions (non-causal). `Qwen3-1.7B` (via Ollama) may explain verified structured results in plain language; it must not create authoritative numbers.
7. What-if simulation estimates schedule and cost effects using explicit, calibrated assumptions. It does not alter actual project records.

---

## 3. Verified Implementation State (as of Milestone 1.1)

### Database, Config & Migrations (Milestone 1.1 — Implemented & Tested)
- **Central Configuration (`backend/config.py`, `.env.example`):** Reads `DATABASE_URL`, `DEFAULT_CURRENCY`, and `DEFAULT_TIMEZONE` from environment/`.env`, resolving relative SQLite paths and normalizing `postgres://` / `postgresql://` to `postgresql+psycopg://`.
- **SQLAlchemy 2 Engine (`backend/database.py`):** Uses `DeclarativeBase`, dialect-aware engine setup (`PRAGMA foreign_keys=ON` for SQLite; `pool_pre_ping=True` for PostgreSQL), `configure_database()`, and `create_tables()` guard against partial `create_all` on Alembic-managed DBs.
- **Alembic Versioning (`alembic.ini`, `alembic/`, `backend/db_migrations.py`):**
  - `0001_baseline`: Captures the 5 legacy tables (`projects`, `prediction_history`, `simulation_history`, `uploaded_datasets`, `imported_records`).
  - `0002_m1_1_foundation`: Adds `organizations`, `users`, `project_assignments`, `working_calendars`, `project_baselines`, `activities`, `activity_dependencies`, `activity_baseline_versions`, `audit_events`, and extends `projects` additively (`organization_id`, `working_calendar_id`, `created_by`, `project_code`, `project_type`, `timezone`, `currency_code`, `Numeric(18, 2)` `approved_budget_amount`, `lifecycle_status`) with compatibility sync listeners.
- **Dependency Validation (`backend/services/dependency_validation.py`):** Enforces Finish-to-Start (`FS`), rejects self-loops, cross-project links, and circular dependencies (`CircularDependencyError`).
- **Live SQLite Preservation (`d:\SiteSense_R\sitesense.db`):** Pre-migration backup saved at `backups/sitesense_pre_m1_1_20261210.db`; live DB migrated to `0002_m1_1_foundation (head)` with all 25 existing project IDs (`1..25`) preserved.
- **PostgreSQL Verification Scope:** DDL compilation (`NUMERIC(18, 2)`) and Alembic `--sql` offline script generation verified under PostgreSQL dialect; live PostgreSQL execution was **not** tested because local `postgresql-x64-17` service is stopped with no configured credentials.

### Authentication, RBAC & Assignments (Milestone 1.2 — Implemented & Tested)
- **Schema & Migration (`alembic/versions/0003_identity_auth.py`, `backend/models_db.py`):** Adds `users.password_hash` (`String(255)`); live `sitesense.db` upgraded cleanly to `0003_identity_auth (head)` with pre-M1.2 backup at `backups/sitesense_pre_m1_2_20261211.db` (`projects=25`, `prediction_history=36`, `simulation_history=10`, `uploaded_datasets=6`, `imported_records=60` preserved).
- **Password & Token Security (`backend/services/auth_service.py`, `backend/config.py`, `requirements.txt`):** Uses `pwdlib[argon2]` (`Argon2Hasher`) with timing-equalized unknown-email checks and `PyJWT` (`HS256`, `exp`, `iss`, `aud`, `sub`) stored in HttpOnly cookie (`sitesense_access_token`) + double-submit CSRF cookie (`sitesense_csrf_token`, header `X-CSRF-Token`) or Bearer fallback. Secrets come from environment / `.env` only (`JWT_SECRET_KEY`).
- **Bootstrap & Audit (`backend/bootstrap_admin.py`, `backend/services/audit_service.py`):** One-time CLI/module initial Admin + Organization bootstrap refusing duplicate `ADMIN` creation (`BootstrapAlreadyCompletedError`), recording mutations in `audit_events`.
- **RBAC Enforcement (`backend/dependencies.py`, `backend/api/auth.py`, `backend/api/admin.py`, updated routers):** `get_current_user`, `require_admin`, and `verify_project_access` reload role/active/org status from DB on every request across `auth`, `admin`, `projects`, `dashboard`, `predictions`, `simulation`, `insights`, `shap_api`, and `ingestion`. Project Managers see only active assigned projects and cannot mutate Admin-only project fields or access Admin endpoints.
- **Role-Aware Frontend Auth (`frontend/src/context/AuthContext.jsx`, `frontend/src/context/useAuth.js`, `frontend/src/components/ProtectedRoute.jsx`, `frontend/src/pages/Login.jsx`, `AdminUsers.jsx`, `AdminAssignments.jsx`, `PlaceholderPage.jsx`, updated `Sidebar.jsx`, `TopBar.jsx`, `Projects.jsx`, `App.jsx`, `api.js`):** Cookie-authenticated sessions with CSRF headers (zero token storage in `localStorage`/`sessionStorage`), protected routes, and role-filtered navigation.

### Admin Project Setup, Calendars & Schedule Management (Milestone 1.3 — Implemented & Tested)
- **Schema & Migration (`alembic/versions/0004_admin_project_setup.py`, `backend/models_db.py`):** Adds `projects.description|site_address|reference_number` and org-scoped `uq_org_project_code`, `project_baselines.working_calendar_id|approval_status`, `activities.zone_label|sort_order|status`, `activity_dependencies.override_reason`, and `prediction_history.project_baseline_id`. Live `sitesense.db` upgraded cleanly to `0004_admin_project_setup (head)` with pre-M1.3 backup at `backups/sitesense_pre_m1_3_20261215.db`.
- **Domain Services & Routers (`backend/services/project_setup_service.py`, `backend/api/calendars.py`, `backend/api/schedule.py`, updated `projects.py` & `predictions.py`):** Centralizes currency (`INR`, `USD`, ...), unit (`m3`, `m2`, `m`, `kg`, `tonnes`, `numbers`, `units`, `lots`), working calendar weekday/holiday calculations (`count_working_days`), Decimal budget allocation checks (`allocated <= approved`), atomic multi-step creation (`POST /api/projects/setup`), immutable baseline versioning, and Finish-to-Start dependency validation reusing `validate_and_create_dependency()`.
- **4-Step Wizard & Schedule UI (`ProjectForm.jsx`, `Projects.jsx`, `ProjectDetail.jsx`, `ScheduleManagement.jsx`, `formatters.js`):** Separates Admin setup from daily observations and computed progress/risk values; exposes read-only assigned project schedules to Project Managers without Admin controls.

### Daily Construction Progress Reporting & Expense Capture (Milestone 2 — Implemented & Tested)
- **Schema & Migration (`alembic/versions/0005_daily_reporting.py`, `backend/models_db.py`):** Adds `daily_reports` (`DRAFT|SUBMITTED|REVIEWED|RETURNED`, optimistic concurrency `version`, unique `(project_id, report_date)`), `daily_activity_progress` (`Numeric(18,4)` + `unit_code_snapshot`), `workforce_observations`, `equipment_observations`, `material_observations`, `delay_events`, and `expense_entries` (`Numeric(18,2)` + project `currency_code`). Live `sitesense.db` upgraded cleanly to `0005_daily_reporting (head)` with pre-M2 backup at `backups/sitesense_pre_m2_20261215.db`.
- **Domain Service & Routers (`backend/services/daily_report_service.py`, `backend/api/daily_reports.py`, `backend/schemas.py`):** Enforces project-timezone future-date checks (`ZoneInfo`), start-date checks, active PM assignment checks, state locks (`DRAFT`/`RETURNED` editable; `SUBMITTED`/`REVIEWED` locked), `Decimal` backend daily expense totals, Admin review/return workflows, and full audit trails in `audit_events`.
- **PM & Admin UI (`DailyReporting.jsx`, `DailyReportHistory.jsx`, `AdminDailyReports.jsx`, updated `Sidebar.jsx`, `MainLayout.jsx`, `App.jsx`, `api.js`):** Section-guided daily submission without dataset uploads, history table, and organization-wide Admin inspection/review/return console.

### Existing Application & Pre-Existing Remaining Items
- **Active Backend & ML (`backend/`):** FastAPI across 13 mounted routers (`auth`, `admin`, `daily_reports` [PM + Admin], `calendars`, `schedule`, `projects`, `dashboard`, `ingestion`, `predictions`, `simulation`, `insights`, `shap_api`) and 8 ML modules (`backend/ml/`, loading `models/saved/*.pkl`).
- **Active Frontend (`frontend/`):** React `19.2.4` + Vite `8.0.4` + Tailwind CSS `3.4.19` + Recharts `3.10.1`. `npm run build` passes cleanly (`2554 modules`, `51.91s`); all M1.2, M1.3, and M2 files have 0 ESLint errors/warnings (`7 problems [6 errors, 1 warning]` remain strictly in untouched pre-existing M0 files: `EmptyState.jsx`, `AIInsights.jsx`, `Dashboard.jsx`, `ExplainableAI.jsx`, `Predictions.jsx`, `Simulation.jsx`).
- **Legacy Root Prototype (Untouched, Unused):** `app.py`, `main.py`, `models.py`, `data_processor.py`, `confidence_estimator.py`, `recommendation_engine.py`, `sitesense_pipeline.py`, root `construction_progress_dataset.csv`.
- **Datasets (`data/`):** Audited in `docs/DATA_AUDIT_REPORT.md` — all 4 CSVs are synthetic/transformed and insufficient for real-world ML training.

### Verified Automated Tests (Executed Dec 15, 2026)
- `python -m pytest -v` (isolated `tmp_path` DBs; `sitesense.db` SHA-256 verified unchanged before/after) -> **`46 passed, 5 warnings in 91.73s`** (`4` M2 suites + `7` M1.3 suites + `15` M1.2 tests + `14` isolated backend API tests + `6` M1.1 DB/migration tests).
- `cd frontend; npm run build` -> **Passed** (`vite build`, `2554 modules`, `51.91s`). `npm run lint` -> **0 errors in M2 files** (`7 problems (6 errors, 1 warning)` remaining in pre-existing untouched M0 components/pages).

---

## 4. Milestone Roadmap Status
- **Milestone 0 (Done):** Audit, dataset inspection, gap analysis, and redesign docs.
- **Milestone 1.1–1.3 (Done):** Database portability, Alembic foundations (`0001..0004`), JWT/Argon2id/CSRF RBAC, working calendars, 4-step Admin setup wizard, versioned baselines, activities & dependencies.
- **Milestone 2 (Done):** Daily reporting tables (`0005_daily_reporting`), resource/interruption/Decimal expense validation, draft/submit/review/return workflow, PM & Admin UIs (`docs/MILESTONE_2_REPORT.md`, `docs/DAILY_REPORT_USER_GUIDE.md`).
- **Next Authorized Step (Awaiting User Approval):** Milestone 3 — Server-Side Progress, Productivity, Cost Rollups & CPM Schedule Engine.
