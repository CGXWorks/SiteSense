# SiteSense Milestone Roadmap

## Milestone 0 — Requirements and current-state/data audit
**Goal:** Establish what exists and validate the data before code migration.

Tasks:
- Inspect source tree and identify active vs legacy paths.
- Inspect all four reported CSVs: original progress, mapped progress, 3,200 synthetic records and 10-row sample.
- Check schemas, provenance, date coverage, duplicates, missingness, units, IDs, target definitions and distinct project/activity counts.
- Map current UI fields to Admin setup vs daily report vs calculated outputs.
- Review current database, APIs and bugs.
- Finalize architecture and migration plan.

Acceptance:
- `docs/DATA_AUDIT_REPORT.md`, `docs/FEATURE_GAP_ANALYSIS.md`, `docs/TECHNICAL_DECISIONS.md`, `docs/MILESTONE_0_REPORT.md` exist and are based on actual inspected files.
- Unknown data provenance/target quality is explicitly identified.
- No application source/schema is modified during this audit.

## Milestone 1 — Identity, roles and project setup *(Completed — M1.1, M1.2, M1.3)*
- Admin and Project Manager roles (`M1.2`).
- Project assignment and backend authorization (`M1.2`).
- Project create/edit form using `ADMIN_PROJECT_SETUP_SPEC.md` (`M1.3`).
- Currency, approved budget, date baseline, working calendars, and lifecycle status (`M1.3`).
- Activity/work-package baseline setup and Finish-to-Start dependencies (`M1.3`).
- PostgreSQL/Alembic migration strategy (`M1.1` + additive `M1.2`/`M1.3` migrations; live PG test pending credentials).

Acceptance: Admin can create multiple projects and assign managers; a manager can only access assigned projects; baseline schedule and budget are versioned. *(Met via M1.1–M1.3; ready for Milestone 2 approval.)*

## Milestone 2 — Daily reporting and expenses *(Completed)*
- Responsive daily report flow with multiple activity rows (`/daily-reports`).
- Workforce, equipment, materials and interruption inputs.
- Categorized expenses with project currency (`Decimal`) and optional activity allocation.
- Draft/submit/review/return/resubmit history with optimistic concurrency and audit trail.
- Server-side validation and duplicate protection (`0005_daily_reporting`).

Acceptance: Assigned manager can submit a daily report and expenses without uploading a dataset; records link to project/activity and preserve history. *(Met via Milestone 2; ready for Milestone 3 approval.)*

## Milestone 3 — Progress, cost and schedule engine
- Planned/actual activity progress and weighted project progress.
- Productivity and remaining quantity.
- Daily expense totals, budget remaining and forecast cost.
- EVM only where activity budgets and planned value curves are properly configured.
- CPM and working calendar.

Acceptance: Metrics reconcile with test fixtures and are calculated server-side with explicit units and dates.

## Milestone 4 — ML dataset and baseline models
- Leakage-safe historical snapshots.
- Target validation and project/time split strategy.
- Productivity baseline, Random Forest, CatBoost and XGBoost comparison.
- MLflow experiment tracking.

Acceptance: Model only proceeds if genuine completed activity outcomes support training; otherwise document data collection plan.

## Milestone 5 — Forecasting and explanations
- Remaining activity duration model.
- CPM-based project finish forecast.
- Delay in working/calendar days.
- SHAP and validated uncertainty.

Acceptance: Held-out results reported against baseline; API records model/baseline versions; insufficient-data state handled.

## Milestone 6 — Resource simulation and recommendations
- Calibrated productivity response model/formula.
- Workforce/equipment/material scenario constraints.
- Schedule and cost recalculation.

Acceptance: Scenarios are labelled estimates, do not change actual data and disclose assumptions.

## Milestone 7 — Qwen assistant
- Qwen3-1.7B local text inference integration.
- Permission-aware structured context from analytics endpoints.
- Optional Qwen3-VL-2B visual analysis only after a separate image use case is validated.

Acceptance: Model explains backend-supplied values; it cannot authoritatively calculate or mutate project metrics.

## Milestone 8 — Hardening and release
- E2E tests, security, deployment, backups, observability, docs and user acceptance.

Acceptance: reproducible release and complete workflow test.

## Sequencing rule
Do not start later milestones just because a previous feature's UI exists. Check each milestone's acceptance criteria and record blockers.
