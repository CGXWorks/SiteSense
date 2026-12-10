# SiteSense Milestone 0 Report — Complete Technical Audit & Redesign Plan

**Project:** SiteSense — AI-Based Construction Progress Monitoring, Budget Intelligence, and Delay Forecasting Platform  
**Workspace:** `d:\SiteSense_R`  
**Audit Date:** December 10, 2026  
**Milestone Status:** Milestone 0 Complete (Audit & Documentation Only — Zero application source code, database schemas, or ML models modified).

---

## 1. Existing Architecture & Workspace State

### 1.1 Workspace State (VCS & Environment)
- **Version Control:** No `.git` repository exists in `d:\SiteSense_R` (`Test-Path d:\SiteSense_R\.git` = `False`). Therefore, uncommitted-change tracking via Git is unavailable.
- **Runtime Environment Observed (`2026-12-08` & `2026-12-10`):**
  - Python `3.13.1` (`C:\Python313\python.exe`) has all runtime dependencies from `requirements.txt` installed (`fastapi 0.162.5`, `uvicorn 0.54.0`, `sqlalchemy 2.1.8`, `pydantic 2.14.3`, `xgboost 3.4.1`, `scikit-learn 1.6.1`, `pandas 2.3.0`, `numpy 2.2.4`, `joblib 1.5.1`, `shap 0.54.1`, `openpyxl 3.1.5`, `aiofiles`, `python-multipart 0.0.33`), **except `pytest`**, which was previously installed in `D:\Expirydate_Extract\python.exe` (no longer present on disk).
  - Node `v22.14.0` and npm `10.9.2` are installed with `frontend/node_modules/` present.
  - Background FastAPI/Vite servers from earlier sessions are stopped; no `.env` file exists.

### 1.2 Active vs. Legacy Code Separation
- **Active Backend (`backend/`):** Modular FastAPI monolith (`backend/main.py`) with SQLAlchemy ORM (`backend/database.py`, `backend/models_db.py`), Pydantic v2 (`backend/schemas.py`), 25-project seeder (`backend/seed_data.py`), 7 REST routers (`backend/api/*.py`), and 8 ML modules (`backend/ml/*.py`) loading `.pkl` binaries from `models/saved/`.
- **Active Frontend (`frontend/`):** React `19.2.4` + Vite `8.0.4` + Tailwind CSS `3.4.19` + React Router `7.18.5` + Recharts `3.10.1` + Lucide React + Axios SPA (`src/App.jsx`, `src/services/api.js`, 3 layout components, 10 UI components, 8 pages).
- **Legacy v0 Prototype (Root `d:\SiteSense_R\`):** `app.py`, `main.py`, `models.py`, `data_processor.py`, `confidence_estimator.py`, `recommendation_engine.py`, `sitesense_pipeline.py`, and root `construction_progress_dataset.csv`. Superseded by `backend/`; currently unused and preserved intact.

---

## 2. Current Application Status (Verified Evidence)

| Component | Current Working State | Verified Issues / Limitations |
|---|---|---|
| **Backend APIs & SQLite (`sitesense.db`)** | Live DB holds `25` projects, `33` prediction logs, `8` simulation logs, `4` uploaded datasets, `40` imported records. 14/14 integration tests in `tests/test_backend_api.py` passed on Nov 12 *prior* to `ingestion.py` rewrite. | Hardcoded `d:\SiteSense_R\sitesense.db` & `models\saved` paths; no auth/RBAC; `ingestion.py` Nov 12 edits not yet re-tested via pytest; `upload_sessions` stored in ephemeral RAM. |
| **ML Pipeline (`backend/ml/`)** | `ProjectPredictor.load_models()` loads `.pkl` artifacts and computes real `shap.TreeExplainer` contributions (`available: True` verified Dec 8). | Trained on 125 jittered samples derived from 25 seeded projects using linear synthetic formula `_compute_synthetic_delay()`; emits XGBoost pickle version warning. |
| **Projects & Simulation Pages** | `Projects.jsx`, `ProjectDetail.jsx`, and `Simulation.jsx` align with backend REST contracts. | `ProjectForm.jsx` mixes Admin setup, daily site metrics, and calculated outputs; hardcodes `$`; triggers ESLint `react-hooks/purity` (`Date.now()`). |
| **Explainable AI (`ExplainableAI.jsx`)** | Backend `/api/shap/{id}` and `/api/shap/global/importance` return valid JSON. | **Crashes in UI:** Reads `result.available`/`result.features` instead of `result.explanation.*` and renders object `<p>{result.explanation}</p>`, throwing a React child error. |
| **Delay Prediction (`Predictions.jsx`)** | Saved-project prediction works and logs history. | Custom input overrides (`custom_inputs`) are silently ignored by backend; factor card reads missing `contributions` key and always renders hardcoded dummy numbers (`+3.2 days`, etc.). |
| **Dashboard (`Dashboard.jsx`)** | Renders 5 KPI cards, Planned vs. Actual BarChart, Risk PieChart. | Bottom cards (`projects_needing_attention`, `recent_predictions`) stay blank because `/api/dashboard/stats` omits them; `/api/dashboard/monthly-performance` uses hardcoded delays and is unused in UI. |
| **Data Ingestion (`DataIngestion.jsx`)** | Updated Nov 12 with dual-schema mapping (`sample_dataset.csv` + `construction_progress_dataset.csv`). | `frontend/dist` is stale (Nov 11); imported rows go only to `imported_records` and never enter `projects` or ML; `validate_mapping` marks rows valid even when `project_name` is unmapped. |
| **Frontend Quality (`npm run lint`)** | Vite production build passed Nov 11 (`2,543` modules). | **`npm run lint` failed on Dec 8 with 15 problems (13 errors, 2 warnings).** Automated Chrome E2E test was blocked (`--remote-debugging-port=9222` missing). |

---

## 3. Dataset Analysis & Data-Quality Summary *(Full tables in `docs/DATA_AUDIT_REPORT.md`)*

1. **`data/construction_progress_dataset.csv` (1,800 rows × 12 cols, SHA-256 `25d6ad5d855aac07`, identical to root CSV):**
   - Represents **15 synthetic block-floor time series** (`block_id` ∈ `{A,B,C}` × `floor_no` ∈ `{1..5}` × `day_number` ∈ `{1..120}`), **not** 1,800 independent projects. Zero missing values, zero exact duplicates.
   - `previous_progress[t+1] == actual_progress[t]` (max diff `0.0`).
   - `delay_days` is an **exact algebraic formula**: `max(0, day_number - 1.2 * actual_progress)` (`corr = 0.999843`, ratio `1.200000` with std `4.22e-15`). No calendar dates, no activities, unlabeled material units (`cement_used`, `steel_used`, `bricks_used`), no budget/expenses.
2. **`data/construction_progress_mapped.csv` (1,800 rows × 11 cols):**
   - Synthetic 1:1 transformation of the 1,800 daily rows into `sample_dataset.csv` column names (`Tower X - Floor Y (Day Z)`), fabricating locations, managers, `Total_Workers = 1.25x`, and scaled equipment/material percentages.
3. **`data/construction_large_scale_dataset.csv` (3,200 rows × 11 cols, generated by `data/generate_large_scale_dataset.py`):**
   - Synthetic project snapshots generated with `seed=42` and explicit linear delay formula + Gaussian noise (`Expected_Delay_Days`: `0.2–20.1`). Contains name collisions (`2,353` unique `Project_Name`s for `3,200` rows), no dates, no activities, no budgets.
4. **`data/sample_dataset.csv` (10 rows × 11 cols):**
   - Hand-crafted 10-project demo upload fixture; already uploaded 4 times into `sitesense.db`.
5. **Data Sufficiency Verdict:** **0 real projects, 0 real completed activities, 0 dated field logs.** Current data **cannot support genuine ML training or evaluation**. SiteSense must collect structured Admin baselines + PM daily reports first and use deterministic productivity + CPM baselines until real completed-activity snapshots accumulate.

---

## 4. Existing Database Assessment & Proposed Structure *(Full details in `docs/FEATURE_GAP_ANALYSIS.md` & `docs/TECHNICAL_DECISIONS.md`)*

- **Current SQLite Schema (`sitesense.db`):** 5 flat tables (`projects`, `prediction_history`, `simulation_history`, `uploaded_datasets`, `imported_records`). Lacks users, RBAC assignments, organizations, currencies, working calendars, activity schedules/dependencies, baseline versions, daily reports, expenses, and audit logs.
- **Proposed Target Structure (PostgreSQL + SQLAlchemy 2 + Alembic):**
  `Organization -> Users & ProjectAssignments -> Projects (+ WorkingCalendars & ProjectBaselines) -> Activities (+ Dependencies & ActivityBaselineVersions) -> DailyReports (+ ActivityProgressEntries, Workforce/Equipment/Material Observations, IssueEvents, ExpenseEntries) -> PredictionRuns & SimulationRuns + AuditEvents`.
- **Safe Migration Path:** Parameterize `DATABASE_URL` -> baseline Alembic on existing 5 tables -> add new relational tables via Alembic migrations -> backfill existing 25 seeded `Project` rows into baseline v1 + default Admin/PM accounts without deleting existing data -> transition from SQLite to PostgreSQL via Docker Compose.

---

## 5. Admin Setup, Daily Reporting & Financial Design Summary

- **Admin Project Form Separation (`ProjectForm.jsx` -> `docs/ADMIN_PROJECT_SETUP_SPEC.md`):**
  - **Keep for Admin:** `name`, `location`, user-linked `project_manager` assignment, `project_type`, `currency_code` + `Decimal` `approved_budget`, `planned_start`, `planned_completion`, `working_calendar`, lifecycle `status` (`Planning`/`Active`/`On Hold`/`Completed`/`Cancelled`), plus hierarchical `activities` & `dependencies`.
  - **Move to PM Daily Report (`docs/DAILY_REPORT_SPEC.md`):** `available_workforce`, `equipment_availability`/downtime, `material_availability`/stock, `weather_condition`/stoppages, plus repeatable `activity_progress_entries`, `issue_events`, and categorized `expense_entries`.
  - **Make System-Calculated Read-Only (`docs/FORMULAS_AND_METRICS.md`):** `planned_progress`, `actual_progress` (weighted, never unweighted mean), productivity, remaining quantity/duration, expected completion, `delay_days` (working/calendar days), `risk_level`, `actual_expense_to_date`, `remaining_budget`, and `EAC`.
- **Budget & EVM:** Explicit ISO 4217 currency (`Decimal`), daily expenses separated from material physical quantities, optional EVM (`PV`, `EV`, `AC`, `SPI`, `CPI`, `EAC = BAC/CPI`) gated behind configured activity budgets and time-phased baselines. All financial math runs strictly in backend domain services.

---

## 6. ML, Simulation & Qwen Architecture Summary

- **ML Plan (`docs/ML_MODEL_PLAN.md`):** Shift target to `remaining_activity_duration_working_days` at historical snapshot $t$ -> feed into Finish-to-Start CPM engine -> derive project completion & delay. Compare: (1) Productivity baseline, (2) Random Forest, (3) CatBoost, (4) XGBoost using strict project-grouped + temporal validation and MLflow tracking. Keep SHAP (labeled non-causal) and replace synthetic residual bins with held-out calibrated uncertainty intervals.
- **Simulation Plan (`docs/FORMULAS_AND_METRICS.md` §10):** Productivity-based response model scaling workforce, equipment, material factor, and working hours -> recompute CPM completion, days saved, incremental resource cost, and revised EAC. Explicitly label unlearned elasticities ($\alpha, \beta$) and unit cost rates as configurable assumptions; never mutate actual project data.
- **Qwen Plan:** `Qwen3-1.7B` via local Ollama acts strictly as a permission-scoped narrative explainer over verified backend payloads (`POST /api/assistant/query`) with deterministic fallback when offline. `Qwen3-VL-2B-Instruct` deferred until a validated image workflow exists.

---

## 7. Recommended Technology Stack & Existing vs. Proposed Summary

- **Retain:** FastAPI modular routers, Pydantic v2, SQLAlchemy 2, React 19 + Vite + Tailwind + Recharts + Lucide + Axios, SHAP `TreeExplainer`, `Simulation.jsx` pattern, deterministic `insights.py` fallback, and `tests/test_backend_api.py`.
- **Add Only Where Justified (`AGENTS.md` Rule 13):** PostgreSQL (`psycopg`), Alembic, JWT + password hashing (`PyJWT` + `pwdlib`/`passlib`), CatBoost + MLflow (at Milestone 4), Ollama HTTP `Qwen3-1.7B` integration (at Milestone 7), and `pytest` + Playwright/Vitest.
- **Postpone/Deprecate:** Legacy root v0 scripts (`app.py`, `main.py`, `models.py`, etc.), unused `backend/ml/pipeline.py`, unused Vite template assets (`App.css`, `hero.png`), synthetic residual `ConfidenceEstimator`, GWO, drone CV, and BIM sync.

---

## 8. Dependency-Ordered Development Roadmap (Milestones 1–8)

| Milestone | Scope | Key Dependencies | Acceptance Gate |
|---|---|---|---|
| **M0 (Done)** | Complete audit, dataset/DB inspection, gap analysis, architecture & roadmap docs | None | `DATA_AUDIT_REPORT.md`, `FEATURE_GAP_ANALYSIS.md`, `TECHNICAL_DECISIONS.md`, `MILESTONE_0_REPORT.md`, `PROJECT_CONTEXT_SUMMARY.md` created |
| **M1** | Identity, RBAC (`Admin` vs `PM`), project assignments, PostgreSQL/Alembic setup, Admin project/baseline/activity CRUD & dependencies | M0 approval | Admin creates projects/activities/baselines & assigns PMs; PM sees only assigned projects (enforced in backend); Alembic migrations clean |
| **M2** | Daily reporting workflow (`Draft`/`Submit`/`Correction`/`Approval`), multi-activity rows, workforce/equipment/material/issue observations & categorized expenses | M1 | PM submits daily report + expenses without CSV upload; duplicate date protection & audit revisions verified |
| **M3** | Backend calculation engines: weighted progress, rolling productivity, remaining quantity/duration baseline, Finish-to-Start CPM, working calendar, budget/EAC & gated EVM | M1, M2 | All metrics reconcile against deterministic unit test fixtures; zero business math in React or routers |
| **M4** | Leakage-safe snapshot builder, data sufficiency gate, model comparison (Productivity baseline, RF, CatBoost, XGBoost), project/time split validation, MLflow tracking | M2, M3 + sufficient real completed activities | Proceeds to ML training **only** if sufficiency gate passes; otherwise documents collection status |
| **M5** | Activity remaining-duration forecasting service, CPM project finish forecast, working-day delay, SHAP attribution, calibrated uncertainty intervals | M3, M4 | Held-out evaluation beats/compares against baseline; predictions store model/baseline/dataset versions |
| **M6** | Productivity-based What-If simulator (schedule + CPM + incremental cost + revised EAC) with explicit assumption disclosure | M3 (minimum), M5 (optional) | Scenarios do not mutate actual data; assumptions & cost deltas clearly disclosed |
| **M7** | Local `Qwen3-1.7B` explanation assistant (`POST /api/assistant/query`) over authorized backend JSON payloads + offline deterministic fallback | M3, M5 | Qwen never invents numbers, mutates data, or leaks unassigned project metrics |
| **M8** | Stabilization, ESLint cleanup, E2E Playwright/pytest suites, security hardening (CORS, upload limits, auth), Docker Compose & production docs | M1–M7 | Full automated test/lint/build pass and reproducible deployment |

*(Note: Existing UI/API bugs in `ExplainableAI.jsx`, `Predictions.jsx`, `Dashboard.jsx`, and `npm run lint` can either be patched early as a Milestone 1 stabilization prep or replaced cleanly as each corresponding Milestone 1–5 screen is migrated.)*

---

## 9. Unresolved Decisions & Key Risks

1. **Daily Report Approval Policy:** Immediate aggregation on `Submit` vs. requiring `Admin` `Approval` before KPIs/forecasts update.
2. **Default Currency:** Confirm `INR` vs. configurable multi-currency per project (currently UI displays `$` while seed budgets are crore-scale `INR`-like values).
3. **Ingestion Disposition:** Confirm whether `DataIngestion.jsx` becomes an Admin-only initial schedule/history importer in M1/M2 while removing it from routine PM navigation.
4. **Immediate Stabilization Choice:** Confirm whether to patch the existing MVP bugs (`ExplainableAI.jsx`, `Predictions.jsx`, `Dashboard.jsx`, ESLint) as Task 1.0 before Milestone 1 schema/auth work, or proceed directly with Milestone 1 foundation.

---

## 10. Recommended First Implementation Task for Milestone 1

**Task M1.1 — Database Portability, Alembic Baseline & Identity/RBAC + Project Assignment Foundation**

- **Why First:** Every rule in `AGENTS.md` (backend RBAC enforcement, Admin vs. PM project scoping, currency/timezone support, schema migrations without deleting DB, and versioned baselines/activities) depends on establishing `users`, `project_assignments`, `organizations`, `working_calendars`, `project_baselines`, and `activities` under Alembic before building Daily Reporting (M2) or Engines (M3).
- **Primary Files to Touch in Milestone 1 (when authorized):**
  - `backend/config.py` (new: `DATABASE_URL`, JWT secret/settings from env)
  - `backend/database.py` (replace hardcoded `d:\SiteSense_R\sitesense.db` & `declarative_base()` with SQLAlchemy 2 `DeclarativeBase` + env URL)
  - `alembic.ini` & `alembic/` (new: baseline migration + M1 additive schema migration)
  - `backend/models_db.py` (add `Organization`, `User`, `ProjectAssignment`, `WorkingCalendar`, `ProjectBaseline`, `Activity`, `ActivityDependency`, `ActivityBaselineVersion`, `AuditEvent`; align `Project` with `currency_code`, `timezone`, `Numeric(18,2)` budget, `lifecycle_status`)
  - `backend/auth/` or `backend/api/auth.py` + `backend/dependencies.py` (new: password hashing, JWT login, `GET /api/me`, `require_admin`, `get_authorized_project`)
  - `backend/api/projects.py` & `backend/schemas.py` (enforce PM project-assignment filtering; add Admin setup, assignment, baseline, and activity/dependency endpoints)
  - `frontend/src/pages/` & `components/ProjectForm.jsx` (add login/role context and split Admin Project Setup form per `ADMIN_PROJECT_SETUP_SPEC.md`, removing daily observations & calculated progress/risk inputs)
  - `tests/test_backend_api.py` & new `tests/test_auth_and_setup.py` (verify RBAC isolation, baseline versioning, date/currency validation)
- **Milestone 1 Acceptance Tests:**
  1. `alembic upgrade head` runs cleanly against both an existing seeded DB (preserving the 25 demo projects) and an empty DB.
  2. Unauthenticated requests to `/api/projects` return `401 Unauthorized`.
  3. An `Admin` can create projects with explicit currency/timezone/working calendar, define activities + Finish-to-Start dependencies + baseline v1, and assign a `Project Manager`.
  4. A `Project Manager` calling `GET /api/projects` or `GET /api/projects/{id}` sees **only** assigned projects and receives `403 Forbidden` on unassigned projects or Admin-only mutations (`POST /api/projects`, baseline/budget revisions).
  5. Invalid inputs (`planned_completion <= planned_start`, negative budget, unknown currency, circular activity dependency) return `422`/`400` validation errors.
  6. Backend pytest suite, `npm run lint`, and `npm run build` all pass with zero errors.
- **Rollback Plan:** Because M1 changes are additive Alembic migrations and do not drop existing columns/tables until verified, `alembic downgrade <baseline_rev>` cleanly reverts schema additions while keeping `sitesense.db` intact (always back up `sitesense.db` before running the first migration).
