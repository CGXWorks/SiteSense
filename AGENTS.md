# SiteSense Agent Instructions

## Product goal
SiteSense is a construction project monitoring, budget-control and delay-forecasting platform. It supports two principal roles: Admin and Project Manager. Admin manages multiple projects and assigned managers. A Project Manager submits concise daily reports for assigned projects. SiteSense calculates cumulative progress, schedule status, cost metrics and delay forecasts.

## Working rules
1. Read `PROJECT_CONTEXT_SUMMARY.md`, `docs/PRODUCT_REQUIREMENTS.md`, `docs/DAILY_REPORT_SPEC.md`, `docs/ADMIN_PROJECT_SETUP_SPEC.md`, `docs/ARCHITECTURE.md`, `docs/DATA_DICTIONARY.md`, `docs/FORMULAS_AND_METRICS.md`, `docs/ML_MODEL_PLAN.md`, `docs/API_CONTRACTS.md` and `docs/ROADMAP.md` before implementation.
2. Inspect the existing repository before changing it. The active application is reported to live under `backend/` and `frontend/`; root-level Python scripts are legacy until verified otherwise.
3. Preserve working features. Prefer incremental migration and small, reviewable changes over a full rewrite.
4. Never invent model accuracy, dataset provenance, construction outcomes, prediction confidence or completed tests.
5. Clearly label synthetic/demo data. Never train/evaluate claims of real-world model quality using generated records as if they were observed project outcomes.
6. Keep physical progress quantities (m³, m², tonnes, units, metres, etc.) separate from delay outputs. Delay must be displayed in days (state whether working or calendar days).
7. Do not ask Project Managers to upload a complete project dataset every day. The daily workflow is a concise report against an already configured project, schedule and activity list.
8. Planned progress, actual cumulative progress, project risk, cumulative expenses, schedule variance and forecast delay should be computed from source records wherever possible. Do not allow users to edit calculated metrics as if they were raw observations.
9. Enforce role-based access on the backend, not only by hiding frontend controls. Project Managers can access only projects assigned to them. Admins can manage all projects within their organization.
10. Preserve audit history for approved budgets, baseline schedule changes, daily reports and prediction runs. Never silently overwrite historical observations.
11. Validate units, currency, time zones, dates, duplicate submissions, quantity bounds and referential integrity at API boundaries.
12. Do not expose passwords, tokens, `.env` values, or other secrets in source, logs, documentation or generated reports.
13. Before adding a library or service, explain why it is needed and verify whether the current stack can already do the job.
14. Add or update tests for each behavior changed. Run the relevant backend tests, frontend lint and build. Report exact commands and results; do not claim a test passed unless it was run.
15. Keep documentation aligned with the implementation. Update `PROJECT_CONTEXT_SUMMARY.md`, data dictionary and API contracts when behavior changes.

## Milestone discipline
- Work only on the milestone explicitly authorized by the user.
- At the beginning, state the files and modules to inspect/change.
- For schema changes, use database migrations; do not delete or recreate a production database.
- Do not begin later milestones until the current milestone's acceptance criteria are met or blockers are documented.
- If source files or data are unavailable, perform only the work supported by the available files and state the limitation.

## Code quality
- Use typed request/response schemas and clear domain/service boundaries.
- Keep business calculations out of React components and API route handlers; place them in tested domain/service modules.
- Use UTC timestamps internally and display project-local dates consistently.
- Keep currency and quantity units explicit in the data model and UI.
- Use deterministic, reproducible ML pipelines with versioned datasets, features, parameters and evaluation splits.
