# SiteSense Milestone 2 Report — Daily Construction Progress Reporting & Expense Capture

**Date:** December 15, 2026  
**Milestone Scope:** Milestone 2 ONLY (Alembic `0005_daily_reporting`, 7 daily report & observation/expense tables, project-timezone validation, Decimal expense computation, PM draft/submit/resubmit flow, Admin review/return workflow, guided frontend pages, isolated tests, and documentation).  
**Excluded (Deferred to Milestone 3+):** Cumulative progress %, planned-vs-actual dashboards, productivity calculations, Critical Path Method date recalculation, Earned Value Management, ML retraining, SHAP updates, Qwen, and What-If simulation redesign.

---

## 1. Pre-Change Backup & Database Preservation Verification

- **Pre-M2 Backup Created & Verified:** `d:\SiteSense_R\backups\sitesense_pre_m2_20261215.db` (`262,144` bytes via SQLite online `backup()`, `PRAGMA integrity_check = [('ok',)]`).
- **Live Schema Migration (`sitesense.db`):** Upgraded cleanly from `0004_admin_project_setup` to **`0005_daily_reporting (head)`**.
  - Added tables: `daily_reports`, `daily_activity_progress`, `workforce_observations`, `equipment_observations`, `material_observations`, `delay_events`, `expense_entries`.
- **Database Preservation & Invariance:**
  - `sitesense.db` retained all pre-existing rows intact (`projects=25`, `prediction_history=36`, `simulation_history=10`, `uploaded_datasets=6`, `imported_records=60`, `users=0`, `organizations=0`).
  - SHA-256 invariance verified before and after running `python -m pytest -v`:
    `F28659883B798132FE98C10682F6D1005306884E3F354A2B9E2B5F9298E180CB` (`HASH_UNCHANGED=True`).

---

## 2. Files Created & Modified

### Created
- `alembic/versions/0005_daily_reporting.py` — Additive Alembic migration creating the 7 daily reporting tables (upgrade + downgrade verified on isolated DBs).
- `backend/services/daily_report_service.py` — DST/timezone report-date validation, active PM assignment enforcement, duplicate project/date guard, optimistic version lock, Decimal expense total computation, Admin review/return transitions, and audit logging.
- `backend/api/daily_reports.py` — Project Manager router (`/api/daily-reports*`) and Admin monitoring router (`/api/admin/daily-reports*`).
- `frontend/src/pages/DailyReporting.jsx` — Section-guided Daily Site Reporting page (`/daily-reports`).
- `frontend/src/pages/DailyReportHistory.jsx` — Assigned project report history (`/daily-reports/history`).
- `frontend/src/pages/AdminDailyReports.jsx` — Organization-wide Admin inspection, review, and return console (`/admin/daily-reports`).
- `tests/test_daily_reporting.py` — 4 comprehensive isolated integration suites covering all 30 test requirements in Part 9 + Alembic `0005` downgrade/upgrade.
- `docs/MILESTONE_2_REPORT.md` & `docs/DAILY_REPORT_USER_GUIDE.md`.

### Modified
- `backend/models_db.py`, `backend/schemas.py`, `backend/main.py`.
- `frontend/src/services/api.js`, `frontend/src/layouts/Sidebar.jsx`, `frontend/src/layouts/MainLayout.jsx`, `frontend/src/App.jsx`.
- `tests/test_auth_rbac_assignments.py` (updated frontend route contract assertion to reflect `/daily-reports`, `/daily-reports/history`, and `/admin/daily-reports`).
- Documentation: `PROJECT_CONTEXT_SUMMARY.md`, `docs/ARCHITECTURE.md`, `docs/API_CONTRACTS.md`, `docs/DATA_DICTIONARY.md`, `docs/DAILY_REPORT_SPEC.md`, `docs/ROADMAP.md`.

---

## 3. Automated Checks & Exact Results

| Check | Result | Notes |
|---|---|---|
| `python -m pytest -v` | **46 passed, 5 warnings, 0 errors** (`91.73s`, exit `0`) | Runs `test_daily_reporting.py` (4), `test_admin_project_setup.py` (7), `test_auth_rbac_assignments.py` (15), `test_backend_api.py` (14), `test_database_migrations.py` (6), all against isolated `tmp_path` SQLite DBs. `sitesense.db` SHA-256 unchanged. |
| `cd frontend; npm run lint` | **0 errors in M2 files**; **7 problems (6 errors, 1 warning)** overall (`LINT_EXIT=1`) | Zero new lint issues introduced; all 7 remaining problems live in pre-existing untouched M0 files (`EmptyState.jsx`, `AIInsights.jsx`, `Dashboard.jsx`, `ExplainableAI.jsx`, `Predictions.jsx`, `Simulation.jsx`). |
| `cd frontend; npm run build` | **Passed** (`EXIT=0`) | `vite build` transformed `2554 modules` in `51.91s`. |
| `python -m alembic current` | `0005_daily_reporting (head)` | Confirmed on [sitesense.db](file:///d:/SiteSense_R/sitesense.db). |

---

## 4. Known Limitations & Remaining Work
- **PostgreSQL Runtime Verification:** Local live PostgreSQL execution remains unverified (no running PostgreSQL server/credentials provisioned; schema compatibility tested via SQLAlchemy PostgreSQL DDL & Alembic offline SQL generation).
- **Deferred Analytics & Schedule Computation (Milestone 3+):** Cumulative activity percentages, weighted project progress, cumulative cost rollups, EVM metrics, productivity calculations, and CPM schedule dates remain deferred to Milestone 3.

---

## 5. Next Recommended Step
Upon explicit approval, proceed to **Milestone 3 — Server-Side Progress, Cost & CPM Schedule Engine**:
1. Compute cumulative accepted progress, time-phased planned progress, productivity, and cumulative cost-to-date from Milestone 2 daily reports and Milestone 1.3 baselines.
2. Implement the Finish-to-Start CPM engine respecting each project's `WorkingCalendar` (`total_float`, `critical_path`, forecast finish date).
3. Update `Dashboard.jsx` and `ProjectDetail.jsx` to consume live backend-calculated progress/cost metrics without frontend calculations.
