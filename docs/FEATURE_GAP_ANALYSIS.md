# SiteSense Feature Gap Analysis & Field Mapping (Milestone 0)

**Audit Date:** December 10, 2026  
**Baseline Documents Compared Against:** `AGENTS.md`, `docs/PRODUCT_REQUIREMENTS.md`, `docs/ADMIN_PROJECT_SETUP_SPEC.md`, `docs/DAILY_REPORT_SPEC.md`, `docs/DATA_DICTIONARY.md`, `docs/FORMULAS_AND_METRICS.md`, `docs/API_CONTRACTS.md`, `docs/ML_MODEL_PLAN.md`, `docs/ROADMAP.md`.

---

## 1. Active vs. Legacy Code Classification

| Location | Files | Runtime Role | Classification | Disposition Recommendation |
|---|---|---|---|---|
| `backend/` | `main.py`, `database.py`, `models_db.py`, `schemas.py`, `seed_data.py`, `api/*.py` (7 routers), `ml/*.py` (8 modules) | Active FastAPI REST server, SQLite ORM, ML inference, SHAP explainer | **Active MVP Code** | Retain modular structure; refactor incrementally across Milestones 1–7 |
| `frontend/` | `src/App.jsx`, `services/api.js`, `layouts/*.jsx`, `components/*.jsx`, `pages/*.jsx` (8 pages) | Active React 19 + Vite + Tailwind + Recharts SPA | **Active MVP Code** | Fix broken bindings & ESLint issues; redesign pages for Admin vs. PM workflows |
| `tests/` | `test_backend_api.py` | 14 FastAPI `TestClient` + SQLite persistence tests | **Active Test Suite** | Keep & expand per milestone (note: currently unverified after Nov 12 `ingestion.py` edits) |
| `models/saved/` | `delay_model.pkl`, `risk_classifier.pkl`, `scaler.pkl`, `confidence_estimator.pkl` | Serialized XGBoost/sklearn/confidence artifacts trained from 25 seeded projects | **Active Demo Artifacts** | Retain as demo fallback only; label as synthetic demonstration models |
| `data/` | `sample_dataset.csv`, `construction_progress_dataset.csv`, `construction_progress_mapped.csv`, `construction_large_scale_dataset.csv`, `generate_large_scale_dataset.py` | Demo CSVs & synthetic generator | **Demo / Test Fixtures** | Retain labeled as synthetic/demo; do not treat as real historical outcomes |
| Root `*.py` & root CSV | `app.py`, `main.py`, `models.py`, `data_processor.py`, `confidence_estimator.py`, `recommendation_engine.py`, `sitesense_pipeline.py`, `construction_progress_dataset.csv` | Original v0 single-endpoint FastAPI/CLI prototype with startup retraining on CSV | **Legacy Prototype** | Leave untouched for reference or archive cleanly in Milestone 8; unused by `backend/` |
| `frontend/src/App.css`, `frontend/src/assets/hero.png`, `react.svg`, `vite.svg` | Unused Vite starter CSS/assets (not imported by `App.jsx` or `main.jsx`) | **Unused Starter Artifacts** | Safe to clean up during frontend polish |

---

## 2. Current `ProjectForm.jsx` Field Separation (Phase 3 Audit)

Inspection of `frontend/src/components/ProjectForm.jsx` (lines 4–254) and `backend/schemas.py` (`ProjectCreate`, lines 11–26) shows **15 editable fields** mixed together on one flat form. Per `docs/ADMIN_PROJECT_SETUP_SPEC.md` and `docs/DAILY_REPORT_SPEC.md`, they must be separated as follows:

| Current Field (`ProjectForm.jsx` / `ProjectCreate`) | Current Type & Default | Target Category | Target Behavior & Owner |
|---|---|---|---|
| `name` (Project Name) | Required string | **Admin Project Setup** | Keep; Admin creates once; pair with unique `project_code` |
| `location` (Location) | Required string | **Admin Project Setup** | Keep; Admin sets site locality/address + project `timezone` |
| `project_manager` | Free-text string | **Admin Project Setup (Redesign)** | Replace free text with user assignment FK (`project_assignments` linking to active PM `users` row) |
| `budget` (Budget `$`) | `float > 0` (default `1000000`, hardcoded `$` label) | **Admin Project Setup (Redesign)** | Relabel **"Approved Budget"**; store `Decimal` + explicit ISO 4217 `currency_code` (e.g., `INR`/`USD`); support `project_baselines` revisions |
| `planned_start` | Date string (`YYYY-MM-DD`) | **Admin Project Setup** | Keep; baseline start date stored in `projects` & `project_baselines` |
| `planned_completion` | Date string (`YYYY-MM-DD`) | **Admin Project Setup** | Keep; validate `planned_completion > planned_start`; tie to `working_calendar` |
| `status` | Dropdown (`Active`, `At Risk`, `Completed`, `On Hold`) | **Admin Project Setup (Controlled)** | Lifecycle status (`Planning`, `Active`, `On Hold`, `Completed`, `Cancelled`); remove `"At Risk"` from lifecycle status (risk is a computed indicator, not a lifecycle state) |
| `planned_progress` (`%`) | Editable float (`0–100`) | **System-Calculated (Remove from Form)** | Compute read-only from time-phased baseline schedule / activity weights as of selected date |
| `actual_progress` (`%`) | Editable float (`0–100`) | **System-Calculated (Remove from Form)** | Compute read-only from weighted cumulative accepted quantities logged in daily reports |
| `risk_level` (`Low`/`Medium`/`High`) | Editable dropdown | **System-Calculated (Remove from Form)** | Compute server-side from forecast delay, float, cost variance, and issue signals; permit Admin override only via audited action |
| `total_workforce` | Required `int > 0` | **Admin Resource Plan (Optional)** | Move out of daily metrics into optional activity/project resource plan (`planned_workforce`) |
| `available_workforce` | Editable `int >= 0` | **PM Daily Reporting** | Move to dated `workforce_observations` (`workers_present`, `productive_hours`, `overtime_hours`, `idle_hours`) |
| `equipment_availability` (`%`) | Editable float (`0–100`) | **PM Daily Reporting** | Move to dated `equipment_observations` (downtime flag, operating/downtime hours, reason) |
| `material_availability` (`%`) | Editable float (`0–100`) | **PM Daily Reporting** | Move to dated `material_observations` (material type, opening/delivered/consumed/closing stock, shortage flag) |
| `weather_condition` (`Good`/`Fair`/`Poor`) | Editable dropdown | **PM Daily Reporting** | Move to dated `daily_reports` / `issue_events` (weather category + stoppage hours) |

### Missing Required Admin Setup & PM Daily Report Entities
- **Missing from Admin Setup:** Organization/tenant, user accounts & RBAC roles, `project_type`, `currency_code`, `timezone`, `working_calendar` (workdays/week, holidays, hours/day), work packages / `activities` (with `planned_total_quantity`, `unit_code`, activity budget/weights, baseline start/finish, milestones), `activity_dependencies` (Finish-to-Start), and versioned `project_baselines`.
- **Missing from PM Daily Workflow:** `daily_reports` (with `Draft`/`Submitted`/`Needs Correction`/`Approved` + immutable revisions), repeatable `activity_progress_entries` (`work_completed_quantity`, `accepted_quantity`, `rejected_quantity`, `unit_code`, `work_hours`, `remarks`), `issue_events`, categorized `expense_entries` (`Labour`, `Materials`, `Equipment`, `Subcontractor`, `Logistics/Transport`, `Permits/Fees`, `Other` with currency), and evidence attachments.

---

## 3. Existing vs. Proposed Functionality Matrix

| Capability Area | Current Implementation (`backend/` + `frontend/`) | Target Requirement (`docs/`) | Gap Classification & Verified Bugs |
|---|---|---|---|
| **Identity, Auth & RBAC** | None. TopBar hardcodes `"PM / Project Manager"`; any caller can view/edit/delete any project; CORS `allow_origins=["*"]`. | Login/auth (`GET /api/me`), Admin vs. PM roles enforced on backend dependencies (`AGENTS.md` Rule 9). PM sees only assigned projects. | **Missing (Critical Security/Design Gap)** |
| **Project Setup & Hierarchy** | Flat `projects` table (25 seeded rows). No blocks/floors, activities, dependencies, calendars, or baseline versions. | `Organization -> Users -> Projects -> Blocks/Zones -> Activities -> Daily Reports` with versioned baselines & budgets. | **Missing Core Domain** |
| **Daily Reporting** | No daily report module exists. Users must either edit whole project rows or upload CSVs in Data Ingestion. | Guided mobile-friendly Daily Report (`Draft` -> `Submit` -> immutable revision history, duplicate `(project_id, report_date)` protection). | **Missing Core Workflow** |
| **Data Ingestion** | 4-step CSV/XLSX wizard in `ingestion.py` + `DataIngestion.jsx` with fuzzy column mapper & 3.2k generator. | Optional initial setup/historical import preserving raw checksums (`AGENTS.md`: daily reporting must NOT require CSV uploads). | **Partially Built + Disconnected:** Imports write only to `imported_records` (invisible to `projects`/Dashboard/ML); `validate_mapping` counts rows valid even if `project_name` unmapped; `upload_sessions` is ephemeral RAM; untested since Nov 12 rewrite. |
| **Dashboard (`Dashboard.jsx` & `dashboard.py`)** | 5 KPI cards, Planned vs. Actual BarChart (top 10), Risk Donut. | Role-specific Admin & PM dashboards with budget/EAC, overdue activities, expense trends, attention alerts, recent forecasts. | **Broken UI Contract:** `Dashboard.jsx` reads `stats.projects_needing_attention` & `stats.recent_predictions`, which `DashboardStats` does not return. `getMonthlyPerformance()` returns hardcoded delay series (`3.8, 4.1...`) and is unused by UI. |
| **Progress, Schedule & CPM Engine** | None. Progress % and dates are static project fields; no CPM forward/backward pass, float, or working calendar. | Server-side weighted physical progress, rolling productivity, remaining quantity/duration baseline, Finish-to-Start CPM, working/calendar day convention. | **Missing Core Engine** |
| **Budget & Expenses** | Single `budget: float` field on `Project` formatted with `$` in `ProjectDetail.jsx` & `ProjectForm.jsx`. | Project `currency_code`, `Decimal` amounts, activity budget allocation, categorized daily `expense_entries`, cumulative spend, remaining budget, EAC, optional EVM (`PV/EV/AC/SPI/CPI`). | **Missing Core Financial Module** |
| **Delay Prediction (`Predictions.jsx` & `predictions.py`)** | XGBoost regressor + classifier + residual confidence on 8 project-level features; persists `PredictionHistory`. | Activity-level remaining duration in working days -> CPM project finish -> delay vs. baseline; baseline comparisons (Productivity, RF, CatBoost, XGBoost); MLflow tracking. | **Broken UI Contract + Synthetic Target:** `Predictions.jsx` sends `custom_inputs` (ignored by backend) and reads `contributions` instead of `feature_importance` (always displays hardcoded `+3.2 days` fallback). Model trained on 125 synthetic jittered rows. |
| **Explainable AI (`ExplainableAI.jsx` & `shap_api.py`)** | Backend `shap.TreeExplainer` works (`available: True`) and `/api/shap/global/importance` works. | SHAP feature attribution (labeled non-causal) + calibrated uncertainty intervals. | **Critical UI Crash:** `ExplainableAI.jsx` misreads nested `result.explanation` object and executes `<p>{result.explanation}</p>`, crashing React; global importance endpoint unused. |
| **What-If Simulation (`Simulation.jsx` & `simulation.py`)** | Sliders (0–100%) call `ProjectPredictor.predict()` with overridden availability; persists `SimulationHistory`. | Productivity-based response model estimating new productivity, remaining duration, days saved, new finish date, incremental cost, and revised EAC without mutating actuals. | **Working MVP (Synthetic Model)** — needs transition to productivity/cost-aware simulation once Milestone 3 & 6 are built. |
| **AI Insights / Qwen (`insights.py` & `AIInsights.jsx`)** | Deterministic rule-based summary & risk factors (`llm_available: False`). UI drops `severity` & `description` from `risk_factors`. | `POST /api/assistant/query` backed by local `Qwen3-1.7B` (Ollama) over permission-checked verified backend metrics (optional `Qwen3-VL-2B` later). | **Deterministic MVP Only** (LLM integration Not Started). |
| **Code Quality / Linting / Build** | `tests/test_backend_api.py` (14 tests); Vite build (`frontend/dist/` from Nov 11). | Clean lint, up-to-date build, full backend/E2E coverage. | **Lint Failing (13 errors, 2 warnings)** on Dec 8; `frontend/dist/` stale; `pytest` missing in active `C:\Python313` env. |

---

## 4. Keep / Improve / Remove-or-Postpone Decisions (Phase 9)

*(Per Milestone 0 rules, nothing is deleted right now; these classify migration disposition.)*

### 4.1 Retain (Working Code & Reusable Foundations)
- **FastAPI modular router layout** (`backend/main.py`, `backend/api/*`) and lifespan pattern (`asynccontextmanager`).
- **Pydantic v2 typed schemas** (`backend/schemas.py`) and Axios API client structure (`frontend/src/services/api.js`).
- **Dark-theme React 19 + Tailwind + Recharts + Lucide UI shell** (`MainLayout.jsx`, `Sidebar.jsx`, `TopBar.jsx`, `StatCard.jsx`, `ProgressBar.jsx`, `RiskBadge.jsx`, `StatusBadge.jsx`, `Modal.jsx`, `ConfirmDialog.jsx`, `LoadingSpinner.jsx`, `EmptyState.jsx`, `ErrorMessage.jsx`).
- **What-If Simulation UX & history persistence** (`Simulation.jsx`, `simulation.py` — contract works cleanly; upgrade internal math in Milestone 6).
- **Deterministic Insights fallback** (`insights.py` rules) as the safe non-LLM baseline.
- **SHAP `TreeExplainer` wrapper** (`backend/ml/shap_explainer.py`, `shap_api.py` backend logic) and `tests/test_backend_api.py` integration test harness.

### 4.2 Improve / Refactor
- **`ProjectForm.jsx` & `Project` ORM model:** Strip time-varying daily observations and computed metrics (`planned_progress`, `actual_progress`, `risk_level`, `available_workforce`, `equipment_availability`, `material_availability`, `weather_condition`); add `currency_code`, `timezone`, `working_calendar`, user assignment FK, `Decimal` budget, and hierarchical `activities` / `project_baselines`.
- **Broken UI-API contracts:** Fix `ExplainableAI.jsx` (`result.explanation` crash), `Predictions.jsx` (`custom_inputs` & hardcoded fallback factors), `Dashboard.jsx` (missing attention/recent predictions & monthly trends), and `AIInsights.jsx` (`severity` & `description`).
- **ESLint & Deprecations:** Resolve all 15 ESLint issues (including `Date.now()` impurity in `ProjectForm.jsx`), replace hardcoded `d:\SiteSense_R` paths with relative/env paths, replace `declarative_base()` & `datetime.utcnow()`, and fix `XGBoost` serialization format (`save_model` `.json`/`.ubj`).
- **Database & Migrations:** Migrate from flat SQLite schema to normalized PostgreSQL + SQLAlchemy 2 + Alembic migrations.
- **Ingestion Module (`ingestion.py`):** Repurpose from daily workflow into an *optional* initial project/schedule/historical import that preserves raw checksums (`uploaded_datasets`) and maps into normalized `projects`/`activities` rather than an isolated `imported_records` dead-end.

### 4.3 Postpone or Deprecate/Remove Later (Redundant / Premature)
- **Legacy Root v0 Scripts** (`app.py`, `main.py`, `models.py`, `data_processor.py`, `confidence_estimator.py`, `recommendation_engine.py`, `sitesense_pipeline.py`): Redundant vs. `backend/`; archive or remove in Milestone 8 once parity is confirmed.
- **Unused `backend/ml/pipeline.py` (`SiteSensePipeline`):** Redundant wrapper unused by any router; remove or consolidate into a domain forecasting service.
- **Unused Vite Starter Assets** (`frontend/src/App.css`, `assets/hero.png`, `react.svg`, `vite.svg`): Dead template files.
- **Synthetic Residual `ConfidenceEstimator` (`backend/ml/confidence.py`):** Replace in Milestone 5 with held-out validated prediction intervals (quantile/conformal); do not treat synthetic training residual bins as calibrated uncertainty.
- **Premature Advanced Features (Postpone per `PRODUCT_REQUIREMENTS.md` §8 & `ROADMAP.md`):** Grey Wolf Optimizer (GWO), deep learning, drone photogrammetry/CV progress, BIM sync, multi-agent orchestration, and Qwen3-VL-2B visual analysis (postpone until Milestones 1–7 core data, schedule, and text Qwen3-1.7B are verified).
