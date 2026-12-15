# SiteSense Milestone 1.3 Report — Admin Project Setup, Baseline Schedule & Activity Management

**Date:** December 15, 2026  
**Milestone Scope:** Milestone 1.3 ONLY (Alembic `0004_admin_project_setup`, working calendars, transactional Admin project setup, versioned project baselines, construction activities with physical units, Finish-to-Start dependencies, budget allocation validation, 4-step frontend wizard, project detail schedule workspace, isolated tests, and documentation).  
**Excluded (Deferred to Milestone 2+):** Daily Project Manager progress reporting, daily workforce/equipment/material/expense records, productivity/CPM/EVM calculations, ML retraining, SHAP/simulation updates, and Qwen integration.

---

## 1. Pre-Change Backup & Database Preservation Verification

- **Pre-M1.3 Backup Created & Verified:** `d:\SiteSense_R\backups\sitesense_pre_m1_3_20261215.db` (`233,472` bytes via SQLite `backup()`, `PRAGMA integrity_check = [('ok',)]`).
- **Live Schema Migration (`sitesense.db`):** Upgraded cleanly from `0003_identity_auth` to **`0004_admin_project_setup (head)`**.
  - Added `projects.description`, `projects.site_address`, `projects.reference_number`, and per-organization unique constraint `uq_org_project_code` (replacing global unique index on `project_code`).
  - Added `project_baselines.working_calendar_id` and `project_baselines.approval_status`.
  - Added `activities.zone_label`, `activities.sort_order`, and `activities.status`.
  - Added `activity_dependencies.override_reason`.
  - Added `prediction_history.project_baseline_id` FK (`ondelete="SET NULL"`) so new predictions retain baseline version provenance.
- **Database Preservation & Invariance:**
  - `sitesense.db` retained all pre-existing records intact (`projects=25`, `prediction_history=36`, `simulation_history=10`, `uploaded_datasets=6`, `imported_records=60`, `users=0`, `organizations=0`). No default Admin credentials were invented or auto-seeded.
  - SHA-256 invariance verified before and after running `python -m pytest -v`: `844F0257CD369A6917DCA9A77C57559F9871A3DC060872BC6680C81391E9B632` (`HASH_UNCHANGED=True`).

---

## 2. Files Created & Modified

### Created
- `alembic/versions/0004_admin_project_setup.py` — Additive Alembic migration (tested upgrade + downgrade on isolated DB copies).
- `backend/services/project_setup_service.py` — Domain validations (`SUPPORTED_CURRENCIES`, `SUPPORTED_UNITS`, timezone checks), working calendar working-day math (`count_working_days()`), Decimal budget allocation validation (`ensure_budget_within_approved()`), transactional `create_project_with_setup()`, and immutable `create_baseline_revision()`.
- `backend/api/calendars.py` — `/api/calendars/metadata` and Admin-protected organization calendar CRUD (`GET/POST/PUT/DELETE /api/calendars`).
- `backend/api/schedule.py` — Atomic `POST /api/projects/setup`, `GET /api/projects/{id}/schedule`, `GET/POST /api/projects/{id}/baselines`, `GET/POST/PUT/DELETE /api/projects/{id}/activities`, and `GET/POST/DELETE /api/projects/{id}/dependencies`.
- `frontend/src/utils/formatters.js` — Currency and ISO date helpers (removing hardcoded `$` formatting).
- `frontend/src/pages/ScheduleManagement.jsx` — Admin Working Calendars & Project Schedules console (`/schedule`).
- `tests/test_admin_project_setup.py` — 7 comprehensive isolated integration tests covering all 25 test scenarios from Part 12 plus Alembic `0004` downgrade/upgrade.
- `docs/MILESTONE_1_3_REPORT.md` & `docs/PROJECT_SETUP_USER_GUIDE.md`.

### Modified
- `backend/models_db.py`, `backend/schemas.py`, `backend/api/projects.py`, `backend/api/predictions.py`, `backend/main.py`.
- `frontend/src/services/api.js` — Added `calendarsAPI` and M1.3 `projectsAPI` schedule/baseline/activity/dependency methods.
- `frontend/src/components/ProjectForm.jsx` — Replaced flat prototype form with clean Admin Edit mode + 4-step Admin Setup Wizard (Details -> Activities & Dependencies -> Project Manager -> Review & Create).
- `frontend/src/pages/Projects.jsx` — Updated table to show code, location, manager, ISO-formatted approved budget, planned dates, lifecycle status, and genuine-only risk badge (`has_genuine_risk`).
- `frontend/src/pages/ProjectDetail.jsx` — Rebuilt into tabbed setup/schedule workspace (Activities, FS Dependencies, Baseline History, Working Calendar) with read-only PM view and honest M2–M5 monitoring placeholders.
- `frontend/src/App.jsx` & `frontend/src/layouts/Sidebar.jsx` — Wired `/schedule` to `ScheduleManagement` cleanly.
- Updated docs: `PROJECT_CONTEXT_SUMMARY.md`, `docs/ADMIN_PROJECT_SETUP_SPEC.md`, `docs/API_CONTRACTS.md`, `docs/DATA_DICTIONARY.md`, `docs/ARCHITECTURE.md`, `docs/ROADMAP.md`.

---

## 3. Verification Results

| Check | Outcome | Notes |
|---|---|---|
| `python -m pytest -v` | **42 passed, 5 warnings, 0 errors** (`47.40s`, exit `0`) | Runs `test_admin_project_setup.py` (7), `test_auth_rbac_assignments.py` (15), `test_backend_api.py` (14), `test_database_migrations.py` (6), all against isolated `tmp_path` SQLite DBs. `sitesense.db` SHA-256 unchanged. |
| `cd frontend; npm run lint` | **0 errors in M1.3 files**; **7 problems (6 errors, 1 warning)** overall (`LINT_EXIT=1`) | Down from 12 problems (10 errors, 2 warnings) in M1.2 because `ProjectForm.jsx` and `ProjectDetail.jsx` lint issues were fixed. Remaining 6 errors & 1 warning live in untouched pre-existing M0 files (`EmptyState.jsx`, `AIInsights.jsx`, `Dashboard.jsx`, `ExplainableAI.jsx`, `Predictions.jsx`, `Simulation.jsx`). |
| `cd frontend; npm run build` | **Passed** (`EXIT=0`) | `vite build` transformed `2551 modules` in `1.64s`. |
| `python -m alembic current` | `0004_admin_project_setup (head)` | Confirmed on [sitesense.db](file:///d:/SiteSense_R/sitesense.db). |

---

## 4. Known Limitations & Scope Boundaries
- **PostgreSQL Runtime Verification:** Local PostgreSQL execution remains untested because no live PostgreSQL server/credentials are configured in this workspace; compatibility is covered through SQLAlchemy 2 DDL compilation and Alembic offline SQL tests.
- **Deferred Monitoring & ML Features (Milestone 2+):** Daily site progress reporting, resource/expense tracking, weighted project progress calculations, CPM critical path dates, ML forecasting, SHAP, and Qwen remain deferred to Milestones 2–7.

---

## 5. Recommendation for Milestone 2
Proceed upon explicit approval to **Milestone 2 — Daily Site Reporting & Expense Capture**:
1. Add Alembic migration & ORM models for `daily_reports`, `activity_progress_entries`, `workforce_observations`, `equipment_observations`, `material_observations`, `issue_events`, and `expense_entries`.
2. Enforce assignment-scoped PM draft/submit/correction workflows without dataset uploads, preserving revision audit history.
