# SiteSense — Project Context Summary (Redesign Baseline & Milestone 1.1 State)

**Product:** SiteSense — AI-Powered Construction Progress Monitoring, Budget Intelligence and Delay Forecasting Platform.  
**Last Updated:** December 10, 2026 (Milestone 1.1 Complete — Database Foundation, Portability & Alembic Migrations).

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

### Existing Application & Known Pre-M1.2 Issues
- **Active Backend & ML (`backend/`):** FastAPI `0.162.5` across 7 routers (`dashboard`, `projects`, `ingestion`, `predictions`, `simulation`, `insights`, `shap_api`) and 8 ML modules (`backend/ml/`, loading `models/saved/*.pkl`).
- **Active Frontend (`frontend/`):** React `19.2.4` + Vite `8.0.4` + Tailwind CSS `3.4.19` + Recharts `3.10.1`. Still untouched from prior MVP: `ExplainableAI.jsx`, `Predictions.jsx`, and `Dashboard.jsx` have UI/API contract mismatches; `npm run lint` failed on Dec 8 with 15 problems; `frontend/dist/` is from Nov 11; `ProjectForm.jsx` still uses the flat unsplit fields (targeted for Milestone 1.2).
- **Legacy Root Prototype (Untouched, Unused):** `app.py`, `main.py`, `models.py`, `data_processor.py`, `confidence_estimator.py`, `recommendation_engine.py`, `sitesense_pipeline.py`, root `construction_progress_dataset.csv`.
- **Datasets (`data/`):** Audited in `docs/DATA_AUDIT_REPORT.md` — all 4 CSVs are synthetic/transformed and insufficient for real-world ML training.

### Verified Automated Tests (Executed Dec 10, 2026)
- `python -m pytest tests/test_database_migrations.py tests/test_backend_api.py -v` -> **`20 passed, 6 warnings in 12.95s`** (`6` new M1.1 DB/migration tests + `14` existing backend API tests).

---

## 4. Milestone Roadmap Status
- **Milestone 0 (Done):** Audit, dataset inspection, gap analysis, and redesign docs (`docs/DATA_AUDIT_REPORT.md`, `docs/FEATURE_GAP_ANALYSIS.md`, `docs/TECHNICAL_DECISIONS.md`, `docs/MILESTONE_0_REPORT.md`).
- **Milestone 1.1 (Done):** Database portability, `.env.example`, Alembic baseline + foundation migration, new ORM entities, dependency cycle guard, DB migration guide (`docs/DATABASE_MIGRATION_GUIDE.md`), and tests (`tests/test_database_migrations.py`).
- **Next Authorized Step (Awaiting User Approval):** Milestone 1.2 — Auth/JWT + password hashing, backend RBAC (`Admin` vs `Project Manager` assignment scoping), Admin setup/baseline/activity/assignment APIs, and splitting `ProjectForm.jsx`.
