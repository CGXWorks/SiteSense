# SiteSense API Contracts (Implemented Milestone 1.2 & Target Roadmap)

Routes under **Implemented Endpoints (Milestone 1.2)** reflect live FastAPI routers under `backend/api/`. Remaining sections represent logical roadmap targets for Milestones 1.3–7.

## Implemented Authentication & Session Endpoints (Milestone 1.2 — `backend/api/auth.py`)
- `POST /api/auth/login` — Public. Accepts `LoginRequest` (`email`, `password`). Verifies Argon2id hash via `pwdlib[argon2]`; rejects unknown emails, bad passwords, and inactive users with an identical generic `401`. Issues an HttpOnly JWT cookie (`sitesense_access_token`) plus a readable double-submit CSRF cookie (`sitesense_csrf_token`), and returns `AuthUserResponse`.
- `POST /api/auth/logout` — Requires `get_current_user` (plus `X-CSRF-Token` header on cookie auth). Clears both auth and CSRF cookies and records a `USER_LOGOUT` audit event.
- `GET /api/auth/me` — Requires `get_current_user`. Reloads active user state and `assigned_project_ids` from the database; returns `AuthUserResponse` (never exposes `password_hash`).

## Implemented Admin User & Assignment Endpoints (Milestone 1.2 — `backend/api/admin.py`)
All routes require `require_admin` (`ADMIN` role loaded from DB) and enforce organization ownership:
- `GET /api/admin/users` — List users in Admin's organization (optional `role`, `is_active` query filters).
- `POST /api/admin/users` — Create `PROJECT_MANAGER` or `ADMIN` user inside Admin's organization (`201`, checks email uniqueness with `409`, hashes password via Argon2id, logs `USER_CREATED` audit event).
- `GET /api/admin/users/{user_id}` — Fetch single organization user (`403` cross-org, `404` missing).
- `PATCH /api/admin/users/{user_id}` — Update `full_name`, `role`, or `is_active` within organization; blocks Admin self-deactivation or self-demotion.
- `POST /api/admin/users/{user_id}/deactivate` — Deactivates user (`is_active=False`), closes active `project_assignments` (`ended_at`), and logs `USER_DEACTIVATED`. Immediately invalidates active JWT cookies/tokens on next request.
- `GET /api/admin/projects/{project_id}/assignments` — List active and historical assignments for an organization project.
- `POST /api/admin/projects/{project_id}/assignments` — Assign an active user in the same organization (`400` if user inactive, `403` cross-org, `409` duplicate active assignment).
- `DELETE /api/admin/projects/{project_id}/assignments/{assignment_id}` — End an active assignment (`is_active=False`, sets `ended_at`, logs `PROJECT_ASSIGNMENT_REMOVED`).

## Implemented RBAC-Scoped Existing Endpoints (Milestone 1.2)
All project, analytics, prediction, simulation, insight, SHAP, and ingestion routers enforce `get_current_user` / `require_admin` / `verify_project_access`:
- `GET /api/projects` — Admin sees organization projects; Project Manager sees active assigned projects only.
- `GET /api/projects/{project_id}` — Admin (same org) or actively assigned Project Manager only (`403` otherwise).
- `POST /api/projects` — Admin only (`403` for PM).
- `PUT /api/projects/{project_id}` — Admin (same org) or assigned PM; PM attempts to supply Admin-only fields (`name`, `location`, `project_manager`, `planned_start`, `planned_completion`, `total_workforce`, `budget`, `status`, `risk_level`) are rejected with `403`. `extra="forbid"` rejects unrecognized payload keys.
- `DELETE /api/projects/{project_id}` — Admin only within organization (`403` for PM).
- `GET /api/dashboard/*` — Aggregated strictly over Admin's org projects or PM's assigned projects.
- `POST /api/predictions/predict`, `GET /api/predictions/history`, `POST /api/simulation/simulate`, `GET /api/insights/{project_id}`, `GET /api/shap/{project_id}`, `GET /api/shap/global/importance` — Require authentication; project-scoped actions verify org & assignment (`POST /api/predictions/train` and `POST /api/ingestion/*` require Admin).

## Target Schedule and activities (Milestone 1.3+)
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
