# SiteSense — Project Context Summary (Redesign Baseline & Milestone 1.2 State)

**Product:** SiteSense — AI-Powered Construction Progress Monitoring, Budget Intelligence and Delay Forecasting Platform.  
**Last Updated:** December 11, 2026 (Milestone 1.2 Complete — Authentication, Role-Based Access Control & Project Assignment).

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

### Existing Application & Pre-M1.2 Remaining Items
- **Active Backend & ML (`backend/`):** FastAPI across 9 routers (`auth`, `admin`, `dashboard`, `projects`, `ingestion`, `predictions`, `simulation`, `insights`, `shap_api`) and 8 ML modules (`backend/ml/`, loading `models/saved/*.pkl`).
- **Active Frontend (`frontend/`):** React `19.2.4` + Vite `8.0.4` + Tailwind CSS `3.4.19` + Recharts `3.10.1`. `npm run build` passes cleanly (`dist/` rebuilt); all Milestone 1.2 files have 0 ESLint errors, while untouched pre-existing M0/MVP files (`EmptyState.jsx`, `ProjectForm.jsx`, `AIInsights.jsx`, `Dashboard.jsx`, `ExplainableAI.jsx`, `Predictions.jsx`, `ProjectDetail.jsx`, `Simulation.jsx`) retain 10 pre-existing lint errors and 2 warnings for their upcoming milestones (`ProjectForm.jsx` split in M1.3, analytics pages in M3–M6).
- **Legacy Root Prototype (Untouched, Unused):** `app.py`, `main.py`, `models.py`, `data_processor.py`, `confidence_estimator.py`, `recommendation_engine.py`, `sitesense_pipeline.py`, root `construction_progress_dataset.csv`.
- **Datasets (`data/`):** Audited in `docs/DATA_AUDIT_REPORT.md` — all 4 CSVs are synthetic/transformed and insufficient for real-world ML training.

### Verified Automated Tests (Executed Dec 11, 2026)
- `python -m pytest -v` (isolated `tmp_path` DBs; `sitesense.db` SHA-256 verified unchanged before/after) -> **`35 passed, 1 warning in 17.54s`** (`15` M1.2 auth/RBAC/assignment/migration/route-contract tests + `14` isolated backend API compatibility tests + `6` M1.1 DB/migration tests).
- `cd frontend; npm run build` -> **Passed** (`vite build`, 2550 modules). `npm run lint` -> **0 errors in M1.2 files** (`12 problems (10 errors, 2 warnings)` in pre-existing untouched M0 components/pages).

---

## 4. Milestone Roadmap Status
- **Milestone 0 (Done):** Audit, dataset inspection, gap analysis, and redesign docs (`docs/DATA_AUDIT_REPORT.md`, `docs/FEATURE_GAP_ANALYSIS.md`, `docs/TECHNICAL_DECISIONS.md`, `docs/MILESTONE_0_REPORT.md`).
- **Milestone 1.1 (Done):** Database portability, `.env.example`, Alembic baseline + foundation migration, new ORM entities, dependency cycle guard, DB migration guide (`docs/DATABASE_MIGRATION_GUIDE.md`), and tests (`tests/test_database_migrations.py`).
- **Milestone 1.2 (Done):** Password hashing + JWT HttpOnly cookies + CSRF protection, controlled initial Admin bootstrap, backend RBAC + cross-org & assignment isolation, Admin user/assignment management APIs & UI, role-aware navigation, isolated tests (`tests/test_auth_rbac_assignments.py`), and security docs (`docs/AUTHENTICATION_AND_RBAC.md`, `docs/MILESTONE_1_2_REPORT.md`).
- **Next Authorized Step (Awaiting User Approval):** Milestone 1.3 — Admin Project Setup, Working Calendars, Project Baselines, Activities & Finish-to-Start Dependency APIs, and `ProjectForm.jsx` split per `docs/ADMIN_PROJECT_SETUP_SPEC.md`.
