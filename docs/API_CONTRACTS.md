# SiteSense API Contracts (Implemented Milestone 2 & Target Roadmap)

Routes under **Implemented Endpoints (Milestone 1.2–2)** reflect live FastAPI routers under `backend/api/`. Remaining sections represent logical roadmap targets for Milestones 3–7.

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

## Implemented Working Calendars, Project Setup, Baselines, Activities & Dependencies (Milestone 1.3 — `backend/api/calendars.py`, `backend/api/schedule.py`)
- `GET /api/calendars/metadata` — Authenticated. Returns configured ISO currencies, supported physical quantity units (`m3`, `m2`, `m`, `kg`, `tonnes`, `numbers`, `units`, `lots`), project types, lifecycle statuses, and activity statuses.
- `GET /api/calendars` — Authenticated. Lists organization working calendars (auto-provisions configurable Mon–Sat default if none exist).
- `POST /api/calendars`, `PUT /api/calendars/{calendar_id}`, `DELETE /api/calendars/{calendar_id}` — Admin only within organization. Validates weekdays, timezone (`zoneinfo`), work hours (`0..24`), and duplicate holiday dates.
- `POST /api/projects/setup` — Admin only (`201`). Atomically creates Project, initial `ProjectBaseline` (`v1`, `APPROVED`), `Activity` rows, Finish-to-Start `ActivityDependency` edges, `ActivityBaselineVersion` snapshots, optional active PM `ProjectAssignment`, and `AuditEvent` inside a single transaction.
- `GET /api/projects/{project_id}/schedule` — Admin or actively assigned PM. Returns project details, working calendar, current baseline, baseline version history, activities (with working-day durations), dependencies, budget allocation summary (`approved_budget`, `allocated_budget`, `unallocated_budget`), schedule warnings, and active assignments.
- `GET /api/projects/{project_id}/baselines` — Admin or actively assigned PM. Lists immutable baseline version history (`version DESC`).
- `POST /api/projects/{project_id}/baselines` — Admin only (`201`). Marks prior baselines `is_current=False` without mutating them and creates an incremented approved version recording `reason` and `approved_by`.
- `GET /api/projects/{project_id}/activities` — Admin or assigned PM. Lists project activities, FS dependencies, and budget allocation summary.
- `POST /api/projects/{project_id}/activities`, `PUT /api/projects/{project_id}/activities/{activity_id}`, `DELETE /api/projects/{project_id}/activities/{activity_id}` — Admin only. Validates units, dates, positive quantities, and enforces `allocated_budget <= approved_budget`.
- `GET /api/projects/{project_id}/dependencies` — Admin or assigned PM. Lists Finish-to-Start edges and any schedule date-contradiction warnings.
- `POST /api/projects/{project_id}/dependencies`, `DELETE /api/projects/{project_id}/dependencies/{dependency_id}` — Admin only. Reuses `validate_and_create_dependency()` to reject self-loops, cross-project links, circular graphs, and duplicate edges (`409`), recording optional `override_reason`.

## Implemented Daily Reporting & Expense Endpoints (Milestone 2 — `backend/api/daily_reports.py`)
- `GET /api/daily-reports/metadata` — Authenticated. Returns statuses (`DRAFT`, `SUBMITTED`, `REVIEWED`, `RETURNED`), weather conditions, material availability statuses, units, delay event categories, and expense categories.
- `GET /api/daily-reports` — Authenticated. Lists reports scoped to active assigned projects (PM) or organization (Admin), filterable by `project_id`, `status`, `from_date`, `to_date`.
- `GET /api/daily-reports/{report_id}` — Enforces `verify_project_access()`; returns full nested progress, workforce, equipment, materials, delay events, expense entries, and backend-computed `daily_expense_total` / `daily_expense_total_decimal`.
- `POST /api/daily-reports` — Active assigned PM only (`403` otherwise). Validates project timezone report date (`>= planned_start` and `<= project_local_today`), rejects duplicate `(project_id, report_date)` (`409`), enforces nested activity ownership, unit compatibility, workforce/equipment/material/interruption rules, and Decimal expenses in project currency.
- `PUT /api/daily-reports/{report_id}` — Assigned PM only when `status` is `DRAFT` or `RETURNED` (`409` on `SUBMITTED`/`REVIEWED` or stale `expected_version`).
- `POST /api/daily-reports/{report_id}/submit` — Assigned PM only. Validates either non-work reason or activity progress rows and transitions `DRAFT`/`RETURNED` -> `SUBMITTED`, recording `DAILY_REPORT_SUBMITTED` or `DAILY_REPORT_RESUBMITTED` in `audit_events`.
- `GET /api/admin/daily-reports`, `GET /api/admin/daily-reports/{report_id}` — `require_admin`. Lists/inspects organization reports filtered by `project_id`, `submitted_by_user_id`, `report_date`, `from_date`, `to_date`, and `status`.
- `POST /api/admin/daily-reports/{report_id}/review` — `require_admin`. Transitions `SUBMITTED` -> `REVIEWED` with optional `review_note` (never mutating PM observations).
- `POST /api/admin/daily-reports/{report_id}/return` — `require_admin`. Transitions `SUBMITTED` -> `RETURNED` with mandatory `review_note` (`>= 3` chars).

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
