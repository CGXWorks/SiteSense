# Proposed API Contracts (Logical)

Routes are proposals; inspect existing routes and preserve compatibility where practical.

## Authentication and projects
- `GET /api/me`
- `GET /api/projects` — Admin sees authorized organization projects; Project Manager sees assigned projects only.
- `POST /api/projects` — Admin.
- `GET /api/projects/{project_id}` — role/project authorization required.
- `PATCH /api/projects/{project_id}` — Admin; baseline-sensitive changes require approval/versioning.
- `POST /api/projects/{project_id}/assignments` — Admin.

## Schedule and activities
- `GET /api/projects/{project_id}/activities`
- `POST /api/projects/{project_id}/activities` — Admin.
- `GET /api/projects/{project_id}/schedule`
- `POST /api/projects/{project_id}/baselines` — approved baseline revision, Admin.

## Daily reporting
- `GET /api/projects/{project_id}/daily-reports?from=&to=`
- `POST /api/projects/{project_id}/daily-reports` — create draft/header and activity rows or use a staged draft flow.
- `PATCH /api/daily-reports/{report_id}` — draft/correction workflow only.
- `POST /api/daily-reports/{report_id}/submit`
- `POST /api/daily-reports/{report_id}/approve` — Admin/reviewer if configured.
- `POST /api/daily-reports/{report_id}/request-correction` — Admin/reviewer if configured.

## Expenses
- `POST /api/daily-reports/{report_id}/expenses`
- `GET /api/projects/{project_id}/expenses?from=&to=&category=`

## Analytics and forecasting
- `GET /api/projects/{project_id}/analytics/progress`
- `GET /api/projects/{project_id}/analytics/budget`
- `GET /api/projects/{project_id}/analytics/schedule`
- `POST /api/projects/{project_id}/predictions/forecast`
- `GET /api/projects/{project_id}/predictions/history`
- `POST /api/projects/{project_id}/simulations`

## AI assistant
- `POST /api/assistant/query` — require project ID and user query; authorize access; backend gathers allowed structured analytics and sends a bounded context to Qwen. Return narrative plus metric/source references. Do not expose other project data.

## Contract principles
- Use typed Pydantic schemas and explicit response models.
- Validate units against activity definitions and currency against project currency.
- Enforce authorization in backend dependencies/services.
- Return derived metrics as read-only responses.
- Include as-of timestamp, baseline version and model version in prediction responses.
- Never return invented numeric values when data is missing; use explicit null/insufficient-data states.
