# SiteSense Technical Decisions & Target Architecture Design (Milestone 0)

**Audit Date:** December 10, 2026  
**Status:** Proposed design for Milestones 1–8; no source code or database schema has been modified yet.  
**Reference Specs:** `docs/ARCHITECTURE.md`, `docs/DATA_DICTIONARY.md`, `docs/FORMULAS_AND_METRICS.md`, `docs/ML_MODEL_PLAN.md`, `docs/API_CONTRACTS.md`.

---

## 1. Architectural Style Decision

- **Decision:** Evolve the existing FastAPI + React app as a **Modular Monolith** (`backend/domains/` or service modules + FastAPI routers) rather than splitting into microservices.
- **Rationale:** Current codebase (`backend/main.py` + `backend/api/*`) already follows a single deployable ASGI process with clean router separation. Keeping a modular monolith avoids distributed transaction complexity across daily reports, CPM schedule recomputations, budget rollups, and RBAC checks.
- **Separation of Business Logic (`AGENTS.md` Code Quality):** Move calculations currently living in route handlers (`dashboard.py`, `insights.py`, `simulation.py`) and React components into dedicated domain/service modules (`backend/services/` or `backend/domains/`), leaving React for presentation/form state and FastAPI routers for HTTP validation/auth only.
- **TypeScript Migration (Frontend):** `docs/ARCHITECTURE.md` specifies React + TypeScript. Existing `frontend/` uses React 19 + JSX (`eslint.config.js` targets `**/*.{js,jsx}`, `@types/react` is already in `devDependencies`). **Recommendation:** Introduce TypeScript incrementally (`tsconfig.json`, `.ts`/`.tsx` for new Milestone 1+ API clients, typed schemas, and Admin/PM pages) rather than rewriting working JS files wholesale.

---

## 2. Database & Migration Architecture (Phase 4)

### 2.1 Target Hierarchy & Schema Design
Target engine: **PostgreSQL 15+** accessed via **SQLAlchemy 2** (`DeclarativeBase`, `Mapped`/`mapped_column`) and managed with **Alembic** migrations.

```text
organizations (optional single-tenant default initially)
 └── users (id, email, full_name, password_hash, role_scope, is_active)
      └── project_assignments (user_id <-> project_id, role: ADMIN|PM, active window)
projects (code, name, type, location, timezone, currency_code[ISO 4217], approved_budget[Numeric(18,2)], dates, lifecycle_status, working_calendar_id)
 ├── project_baselines (version, effective_from, approved_by, reason, start, finish, budget, is_current)
 ├── working_calendars (workdays_mask, hours_per_day, holidays JSON/table)
 ├── activities (parent_activity_id, code, name, block_zone, floor_label, type, tracking_method, planned_total_quantity, unit_code, budget_amount[Numeric], baseline_start, baseline_finish, is_milestone)
 │    ├── activity_dependencies (predecessor_id, successor_id, type='FS', lag_working_days)
 │    └── activity_baseline_versions (activity_id, project_baseline_id, quantity, unit, dates, budget, weight)
 ├── daily_reports (project_id, report_date, submitted_by, status[Draft|Submitted|NeedsCorrection|Approved], revision_number, supersedes_report_id, unique active key)
 │    ├── activity_progress_entries (activity_id, work_completed_qty, accepted_qty, rejected_qty, unit_code, work_hours, remarks)
 │    ├── workforce_observations (optional activity_id, workers_present, skilled, unskilled, productive_hours, overtime_hours, idle_hours)
 │    ├── equipment_observations (optional activity_id, equipment_type, available_count, operating_hours, downtime_hours, downtime_reason)
 │    ├── material_observations (optional activity_id, material_type, opening_stock, delivered, consumed, closing_stock, unit_code, shortage_flag)
 │    ├── issue_events (optional activity_id, category, description, lost_hours, started_at, ended_at, resolution_status)
 │    └── expense_entries (optional activity_id, category, amount[Numeric(18,2)], currency_code, incurred_or_paid, vendor_ref, receipt_file_id, created_by)
 ├── prediction_runs (project_id, activity_id, as_of_datetime, remaining_working_days, finish_date, delay_days, day_convention, risk_level, model_version, dataset_version, baseline_version, feature_snapshot_json, explanation_json, uncertainty_json)
 ├── simulation_runs (project_id, activity_id, created_by, baseline_prediction_id, scenario_inputs_json, assumptions_json, forecast_finish_date, delay_days, estimated_incremental_cost)
 ├── uploaded_datasets & imported_records (retained as raw import provenance with SHA-256 checksum & source mapping)
 └── audit_events (actor_id, entity_type, entity_id, action, before_json, after_json, created_at_utc)
```

### 2.2 Incremental Migration Path (SQLite -> PostgreSQL + Alembic)
1. **Step A (Milestone 1.1 — Completed Dec 10, 2026):** Eliminated hardcoded `d:\SiteSense_R\sitesense.db` via `backend/config.py` + `.env.example`; upgraded `backend/database.py` to SQLAlchemy 2 `DeclarativeBase` with dialect-aware engine setup (`PRAGMA foreign_keys=ON` on SQLite, `pool_pre_ping=True` on PostgreSQL).
2. **Step B (Milestone 1.1 — Completed Dec 10, 2026):** Initialized `alembic.ini` & `alembic/` with two revisions: `0001_baseline` (exact 5 pre-existing tables) and `0002_m1_1_foundation` (additive organization, identity, calendar, project extensions, baseline, activity, dependency, and audit tables). Implemented `backend/db_migrations.py` (`verify_baseline_schema` -> `stamp 0001_baseline` -> `upgrade head`) and adopted `sitesense.db` after creating backup `backups/sitesense_pre_m1_1_20261210.db` with all 25 projects preserved.
3. **Step C (PostgreSQL Runtime Verification — Pending Local PG Service):** `postgresql-x64-17` Windows service is currently `Stopped` with no configured credentials. PostgreSQL DDL compilation (`NUMERIC(18, 2)`, constraints, indexes) and Alembic `--sql` offline SQL generation were verified via `tests/test_database_migrations.py`; live PostgreSQL server execution remains to be verified once PostgreSQL credentials/container are provisioned.
4. **Step D (Milestones 1.2–5 Additive Migrations):** Add password/auth columns (M1.2), `daily_reports` + observation/expense tables (M2), and `prediction_runs`/`simulation_runs` (M5–M6) via subsequent Alembic revisions.

---

## 3. Recommended Technology Stack Delta (Verified vs. Proposed)

Per `AGENTS.md` Rule 13, new libraries are proposed only where the current stack (`requirements.txt` + `package.json`) cannot perform the job:

| Layer | Current Stack | Proposed Addition | Justification (Rule 13) |
|---|---|---|---|
| **Database & Migrations** | SQLite + SQLAlchemy `2.1.8` | **PostgreSQL** (`psycopg[binary]`), **Alembic** | SQLite lacks concurrent multi-user row locking and strict migration history; Alembic provides auditable forward/rollback schema revisions. |
| **Auth & Security** | None (`allow_origins=["*"]`) | **PyJWT** (or `python-jose`) + **`pwdlib` / `passlib[bcrypt]`** | Current stack has zero authentication or password hashing; required for backend RBAC (`Admin` vs `PM`). *(FastAPI `OAuth2PasswordBearer` is already built-in.)* |
| **Scheduling / CPM** | None | **Pure Python + `networkx` (optional)** | Standard Python topological sort/DAG pass handles Finish-to-Start CPM with zero extra dependencies; `networkx` optional only if complex network graphs expand. |
| **ML & Tracking** | `xgboost`, `scikit-learn`, `shap`, `pandas`, `numpy`, `joblib` | **`catboost`**, **`mlflow`** (Milestone 4+) | `catboost` is explicitly specified in `ML_MODEL_PLAN.md` for native categorical handling comparison vs RF/XGBoost; `mlflow` provides run/dataset/artifact versioning. Do **not** install until Milestone 4 data sufficiency gate is passed. |
| **Local LLM** | None (`insights.py` stub) | **Ollama HTTP API** (`httpx`, already present/lightweight) + **`Qwen3-1.7B`** (Milestone 7) | Runs locally with zero cloud dependency; accessed over HTTP so core FastAPI remains decoupled if Ollama is stopped. |
| **Testing & Lint** | `pytest` (missing from `C:\Python313`), `eslint` | **`pytest`**, **`httpx`** (for FastAPI TestClient), **`vitest`** / **Playwright** | Needed to run `tests/test_backend_api.py` and verify UI workflows in headless browser automatically. |

---

## 4. Machine Learning Strategy (Phase 5)

### 4.1 Target Reformulation
- **Current (Invalid for Real Use):** Predict synthetic `delay_days` from a single flat snapshot of project percentages (`planned_progress`, `actual_progress`, `progress_gap`, etc.) where targets were generated by a deterministic linear formula.
- **Target (`docs/ML_MODEL_PLAN.md`):**
  1. **Primary ML Target:** `remaining_activity_duration_working_days` at a historical daily snapshot date $t$, computed only after genuine completed activities exist (`actual_finish_date - snapshot_date` in project working days).
  2. **Schedule Aggregation:** Feed predicted remaining durations of active activities into the **Finish-to-Start CPM engine** (`scheduling_engine`) respecting the project's `working_calendar` to compute `forecast_project_finish_date`.
  3. **Project Delay Output:** `project_delay_days = forecast_project_finish_date - current_approved_baseline_completion_date` (explicitly labeled as working or calendar days; never mixed with physical quantity units).

### 4.2 Snapshot Feature Engineering & Leakage Controls
- Features must use **strictly causal data available on or before snapshot date $t$**:
  - `remaining_quantity = max(0, planned_total_quantity - cumulative_accepted_qty_to_t)`
  - Rolling 7-day / 14-day productive-day productivity (`accepted_qty / productive_working_days`, excluding non-working days)
  - Workforce attendance/shortage ratios & cumulative labour hours up to $t$
  - Equipment operating vs. downtime hours up to $t$; material stock/shortage flags up to $t$
  - Weather stoppage hours & cumulative issue-event lost hours up to $t$
  - Predecessor completion state, current total float, elapsed vs. baseline duration, activity type, project type
- **Leakage Rules:** Never include future progress, final accepted quantity, future expenses, eventual issue resolution, or `actual_finish_date` as input features; never split rows of the same project across train and test.

### 4.3 Model Comparison, Validation & Sufficiency Gate
- **Candidate Models:**
  1. **Baseline 1 (Deterministic):** `remaining_quantity / representative_recent_productivity` (guarded against zero division -> return `"insufficient data"`).
  2. **Random Forest Regressor** (`scikit-learn`).
  3. **CatBoost Regressor** (`catboost`).
  4. **XGBoost Regressor** (`xgboost`).
- **Validation Protocol:** Group cross-validation / holdout split **by `project_id`** plus temporal forward validation (train on earlier dates, test on later dates), evaluated via MAE, RMSE, and Median Absolute Error in working days.
- **Data Sufficiency Gate:** **Blocked right now (0 real projects/activities).** Milestones 1–3 must collect real dated observations first. Until sufficient completed activities across multiple independent projects exist, SiteSense will serve deterministic productivity + CPM estimates transparently rather than training on fabricated labels.
- **Explainability:** Retain SHAP `TreeExplainer` for feature attribution (always marked non-causal); replace current training-residual `ConfidenceEstimator` with held-out quantile or conformal prediction intervals in Milestone 5.

---

## 5. Budget Management & EVM Design (Phase 6)

- **Separation of Quantities vs. Money:** Physical material quantities (`cement`, `steel`, `bricks`, `m³`, `tonnes`) tracked in `material_observations` are strictly distinct from monetary `expense_entries` to prevent double counting.
- **Core Entities & Rules:**
  - `Project`: `approved_budget_amount` (`Numeric(18,2)`) + `currency_code` (ISO 4217, e.g., `INR`, `USD`); revisions create `project_baselines` entries.
  - `Activity`: optional `budget_amount` allocation (and weight basis for project progress rollup).
  - `ExpenseEntry`: daily line items categorized into `Labour`, `Materials`, `Equipment`, `Subcontractor`, `Logistics/Transport`, `Permits/Fees`, `Other`, inheriting `project.currency_code` with `incurred_or_paid` flag.
- **Server-Side Calculations (Never Frontend or Qwen):**
  - `actual_expense_to_date = sum(valid expense_entries)`
  - `remaining_approved_budget = approved_budget - actual_expense_to_date`
  - **EVM (Gated in Milestone 3):** Only enabled when activity budgets and time-phased Planned Value (`PV`) baselines are configured: compute `PV`, `EV = sum(activity_budget * actual_activity_pct/100)`, `AC = actual_expense_to_date`, `SPI = EV / PV` (if `PV > 0`), `CPI = EV / AC` (if `AC > 0`), and `EAC = BAC / CPI` (disclosing assumptions; returning `null`/unavailable rather than zero-division placeholders).

---

## 6. Productivity-Based What-If Simulation Strategy (Phase 7)

- **Target Formula Structure (`docs/FORMULAS_AND_METRICS.md` §10):**
  $$P_{\text{scenario}} = P_{\text{base}} \cdot \left(\frac{W_s}{W_{\text{base}}}\right)^{\alpha} \cdot \left(\frac{E_s}{E_{\text{base}}}\right)^{\beta} \cdot M_{\text{factor}} \cdot H_{\text{factor}}$$
  - Inputs adjusted by user: Workforce count/ratio ($W_s$), Equipment availability/hours ($E_s$), Material availability factor ($M_{\text{factor}}$), Working hours/day ($H_{\text{factor}}$).
  - Outputs computed server-side: `scenario_productivity`, `remaining_duration_working_days = remaining_qty / P_scenario`, `days_saved` (after running CPM with updated durations so non-critical tasks don't falsely claim project-level savings!), `new_expected_completion_date`, `incremental_resource_cost`, and `revised_forecast_final_cost`.
- **Epistemic Honesty (Learned vs. Explicit Assumptions):**
  - **Cannot currently be learned:** Neither `construction_progress_dataset.csv` nor seeded projects contain valid empirical productivity elasticities ($\alpha, \beta$) or unit wage/equipment cost rates.
  - **Decision:** In Milestone 6, treat $\alpha, \beta$, diminishing-returns caps, and resource unit cost rates as **explicit, user-configurable scenario assumptions** persisted in `simulation_runs.assumptions_json` and labeled as estimates in the UI. Only calibrate elasticities empirically once sufficient Milestone 2–3 daily productivity records exist. Scenarios never mutate actual `projects`, `activities`, or `daily_reports`.

---

## 7. Qwen Integration Strategy (Phase 8 / Milestone 7)

- **Models:**
  - **`Qwen3-1.7B`** (via local Ollama runtime): Primary text explanation assistant (`POST /api/assistant/query`).
  - **`Qwen3-VL-2B-Instruct`** (Optional future visual assistant): Deferred past MVP until a validated site-photo inspection workflow exists.
- **Strict Grounding & Security Boundary:**
  1. Backend authenticates user and verifies project assignment (`Admin` or assigned `PM`).
  2. Backend services fetch verified structured metrics (progress, CPM delay, budget/EAC, SHAP contributions, recent issues) exclusively for the authorized `project_id`.
  3. Backend injects that bounded JSON context + system prompt rules into Ollama/`Qwen3-1.7B`.
  4. **Prohibitions:** Qwen must never access unauthorized projects, must never compute or override financial/delay/progress numbers independently, and must never mutate database records. If Ollama is unreachable, the endpoint gracefully degrades to the deterministic summary (`insights.py`).

---

## 8. Risks and Unresolved Architectural Decisions

| ID | Risk / Open Decision | Impact | Mitigation / Decision Needed Before Implementation |
|---|---|---|---|
| **R1 / D1** | **Daily Report Approval Policy** | Should `daily_reports` drive dashboard progress/costs immediately upon `Submit`, or only after `Admin` `Approval`? | Recommend configurable org/project toggle (default: auto-accept `Submitted` for solo/small teams; optional `Approval Required` gate). Needs user sign-off in Milestone 2. |
| **R2 / D2** | **Default Currency & Cost Codes** | Existing `ProjectForm.jsx` / `ProjectDetail.jsx` hardcode `$` while `seed_data.py` uses Indian cities & crore-scale numbers (`45,000,000`–`500,000,000`). | Adopt `currency_code` per project (default `INR`, configurable `USD`/`EUR`/etc.) formatted via `Intl.NumberFormat`. Confirm default currency. |
| **R3 / D3** | **Workforce Duplication Across Multiple Activities** | If a single Daily Report updates 3 activities, entering total site workers on each row triple-counts labor. | Store `workforce_observations` once at `daily_report` header level by default, with optional per-activity allocation only when explicit (`DATA_DICTIONARY.md` rule). |
| **R4 / D4** | **Legacy Ingestion Pipeline Disposition** | `imported_records` currently sits disconnected from `projects`, and `data/` contains 1,800 transformed daily logs masquerading as 1,800 projects. | Repurpose `ingestion.py` in Milestone 1/2 for optional initial baseline/activity schedule import (admin-only), rather than daily PM updates. |
| **R5** | **Synthetic Data Misinterpretation** | Reviewers might mistake current `R² = 0.9931` (on 125 synthetic rows) or `construction_large_scale_dataset.csv` for real model accuracy. | Add explicit `"Synthetic Demo Mode — Not Calibrated on Real Field Outcomes"` badges across existing Prediction/SHAP/Simulation UI until Milestone 4–5 real data gates pass. |
| **R6** | **Broken Live UI & Lint Debt** | `ExplainableAI.jsx` crashes on click; `Predictions.jsx` & `Dashboard.jsx` show wrong/empty panels; `npm run lint` fails with 15 issues; `pytest` missing in active Python env. | Address immediate fixes safely or refactor cleanly during Milestone 1–3 stabilization without dropping working APIs. |
