# SiteSense Milestone 1.1 Report — Database Foundation, Portability & Alembic Migrations

**Date:** December 10, 2026  
**Milestone Scope:** Milestone 1.1 ONLY (Database portability, Alembic schema versioning, organization/identity/calendar/baseline/activity/dependency/audit schema, backward compatibility, and tests).  
**Excluded (Deferred to Milestone 1.2+):** JWT auth, password hashing, login UI, RBAC endpoint guards, `ProjectForm.jsx` redesign, daily reporting, budget dashboards, ML retraining, and Qwen integration.

---

## 1. Pre-Change Backup & Preservation Verification

- **Existing DB Checked:** `d:\SiteSense_R\sitesense.db` (`45,056` bytes, `PRAGMA integrity_check = ('ok',)`, `PRAGMA foreign_key_check = []`).
- **Backup Created & Restore Verified:** `d:\SiteSense_R\backups\sitesense_pre_m1_1_20261210.db` (`45,056` bytes) via SQLite online `backup()` API, verified with test restore to a temporary scratch path (`PRAGMA integrity_check = 'ok'`).
- **Pre-Migration Baseline Counts:** `projects=25` (IDs `1..25`), `prediction_history=33`, `simulation_history=8`, `uploaded_datasets=4`, `imported_records=40`.
- **PostgreSQL Availability Check:** `postgresql-x64-17` Windows service is installed in `Stopped` state (`Get-Service`), with no local connection credentials configured.

---

## 2. Files Created & Modified

### Created
- `backend/config.py` — Central environment/.env configuration loader (`DATABASE_URL`, `DEFAULT_CURRENCY`, `DEFAULT_TIMEZONE`) with URL normalization and zero hardcoded paths.
- `.env.example` — Placeholder environment config (no secrets).
- `alembic.ini` — Alembic configuration (`script_location = alembic`, `path_separator = os`).
- `alembic/env.py` — Online/offline Alembic environment connected to `Base.metadata`, `DATABASE_URL`, and dialect-aware `render_as_batch` (enabled for SQLite).
- `alembic/script.py.mako` — Migration script template.
- `alembic/versions/0001_baseline_existing_tables.py` — Baseline revision matching all 5 existing pre-Alembic tables.
- `alembic/versions/0002_milestone_1_1_foundation.py` — Additive Milestone 1.1 migration adding 9 foundation tables, extending `projects` cleanly, and backfilling `approved_budget_amount` (`Numeric(18, 2)`) and `lifecycle_status`.
- `backend/db_migrations.py` — Baseline schema verifier (`verify_baseline_schema`) and safe adoption helper (`adopt_and_upgrade`).
- `backend/services/__init__.py` & `backend/services/dependency_validation.py` — Service-level Finish-to-Start dependency validator preventing self-loops, cross-project links, and circular dependency graphs (`CircularDependencyError`).
- `tests/test_database_migrations.py` — 6 automated database & migration tests.
- `backups/sitesense_pre_m1_1_20261210.db` — Verified pre-migration backup.
- `docs/DATABASE_MIGRATION_GUIDE.md` & `docs/MILESTONE_1_1_REPORT.md`.

### Modified
- `requirements.txt` — Added `alembic>=1.13.0`, `psycopg[binary]>=3.1.0`, and `pytest>=8.0.0`.
- `backend/database.py` — Migrated to SQLAlchemy 2 `DeclarativeBase`, environment-driven `DATABASE_URL`, `create_configured_engine()`, SQLite `PRAGMA foreign_keys=ON`, `pool_pre_ping=True` for PostgreSQL, `configure_database()`, and `create_tables()` guard against partial `create_all` on Alembic-managed DBs.
- `backend/models_db.py` — Added `Organization`, `User`, `ProjectAssignment`, `WorkingCalendar`, `ProjectBaseline`, `Activity`, `ActivityDependency`, `ActivityBaselineVersion`, `AuditEvent`; extended `Project` additively while keeping all 18 original fields and adding a `before_insert`/`before_update` sync adapter for `Decimal` `approved_budget_amount` and `lifecycle_status`; replaced deprecated `datetime.utcnow()` with timezone-aware `utc_now()`.
- `docs/ARCHITECTURE.md`, `docs/DATA_DICTIONARY.md`, `docs/TECHNICAL_DECISIONS.md`, and `PROJECT_CONTEXT_SUMMARY.md` — Merged Milestone 1.1 implemented state and recovery details.

---

## 3. New Database Entities & Relationships Summary

- **Organization & Identity:** `organizations` -> `users` (`ADMIN`/`PROJECT_MANAGER`), `projects`, `working_calendars`; `project_assignments` linking `projects` and `users` with unique `(project_id, user_id, assignment_role)`.
- **Scheduling & Baselines:** `working_calendars` -> `projects`; `project_baselines` (unique `(project_id, version)`); `activities` (self-referencing hierarchy, `Numeric(18, 4)` quantity + `unit_code`, `Numeric(18, 2)` budget); `activity_dependencies` (`FS` only initially, no self-loop constraint + BFS cycle guard); `activity_baseline_versions` linking `activities` to `project_baselines`.
- **Audit:** `audit_events` recording `actor_id`, `entity_type`, `entity_id`, `action`, `before_json`, `after_json`, and UTC `created_at`.
- **Compatibility Preserved:** All 18 existing `projects` columns plus `prediction_history`, `simulation_history`, `uploaded_datasets`, and `imported_records` remain intact.

---

## 4. Migration Strategy & Adoption Result

- Live `sitesense.db` was safely migrated to `0002_m1_1_foundation (head)` (`PRAGMA integrity_check = 'ok'`).
- All 25 pre-existing projects (`id = 1..25`) were preserved with `approved_budget_amount` backfilled as `Numeric(18, 2)` (`Decimal`), `currency_code='INR'`, `timezone='Asia/Kolkata'`, and `lifecycle_status` populated.

---

## 5. Tests Executed & Actual Results

Command executed: `python -m pytest tests/test_database_migrations.py tests/test_backend_api.py -v`

- **Result:** **`20 passed, 6 warnings in 12.95s`** (exit code `0`).
  - `tests/test_database_migrations.py`: **6 / 6 PASSED** (fresh DB creation, Alembic upgrade + disposable downgrade, copy migration preserving all row counts/IDs/predictions/simulations, relational constraints + circular dependency rejection + FK `IntegrityError` + `Decimal` precision, env var `DATABASE_URL` config, PostgreSQL DDL compilation + Alembic `--sql` offline SQL generation).
  - `tests/test_backend_api.py`: **14 / 14 PASSED** (existing dashboard, projects CRUD/filter, predictions, simulation, insights, SHAP, ingestion, and SQLite persistence tests all remain green).
- **Alembic CLI Verification:**
  - `python -m alembic current` -> `0002_m1_1_foundation (head)`
  - `python -m alembic history` -> `<base> -> 0001_baseline -> 0002_m1_1_foundation (head)`

---

## 6. Remaining Issues & PostgreSQL Limitations

- **Live PostgreSQL Server Untested:** Local `postgresql-x64-17` service was `Stopped` and no PostgreSQL credentials/database were provisioned; therefore, PostgreSQL compatibility was verified via SQLAlchemy PostgreSQL DDL compilation (`CreateTable.compile(postgresql.dialect())`) and Alembic `--sql` offline SQL generation, **not** by executing migrations against a running PostgreSQL instance.
- **External Running Processes:** Note that external `python`/`node` processes (started before Milestone 1.1) were observed running on the machine; restarting them loads the updated `backend/database.py` and `backend/models_db.py`.
- **Unchanged Earlier Frontend/MVP Issues (Out of M1.1 Scope):** ESLint errors (`15` problems in `frontend/`), `ExplainableAI.jsx` / `Predictions.jsx` / `Dashboard.jsx` UI bugs, and missing auth/RBAC remain intentionally untouched for their respective milestones.

---

## 7. Recommendation for Milestone 1.2

Proceed next with **Milestone 1.2 — Identity, Authentication & Backend RBAC + Admin Project Setup API/UI**:
1. Add password hashing + JWT auth (`users.password_hash` via Alembic migration `0003`, login endpoint, `GET /api/me`).
2. Enforce backend authorization dependencies (`require_admin`, assignment-scoped PM access on `GET /api/projects*`).
3. Add Admin CRUD endpoints for `project_baselines`, `activities`, `activity_dependencies` (wired to `validate_and_create_dependency`), `project_assignments`, and `audit_events`.
4. Split `frontend/src/components/ProjectForm.jsx` per `docs/ADMIN_PROJECT_SETUP_SPEC.md` and connect role-aware login/project management.
