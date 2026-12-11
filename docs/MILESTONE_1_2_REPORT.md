# SiteSense Milestone 1.2 Report — Authentication, RBAC & Project Assignment

**Date:** December 11, 2026  
**Milestone Scope:** Milestone 1.2 ONLY (Password hashing, JWT HttpOnly cookie auth + CSRF, initial Admin bootstrap, backend RBAC, Admin user & project assignment endpoints, role-aware frontend navigation, isolated automated tests, and documentation).  
**Excluded (Deferred to Milestone 1.3 / Milestone 2+):** Daily progress forms, daily expense records, productivity/CPM/budget calculations, `ProjectForm.jsx` setup split, ML training/retraining, and Qwen LLM integration.

---

## 1. Pre-Change Backup & Database Preservation Verification

- **Pre-M1.2 Backup Created & Verified:** `d:\SiteSense_R\backups\sitesense_pre_m1_2_20261211.db` (`233,472` bytes at backup time; `PRAGMA integrity_check = [('ok',)]`).
- **Live Schema Migration (`sitesense.db`):** Upgraded cleanly from `0002_m1_1_foundation` to **`0003_identity_auth (head)`** adding `users.password_hash` (`String(255)`).
- **Post-Test Database Integrity & Invariance:**
  - Read-only check on `d:\SiteSense_R\sitesense.db`: `PRAGMA integrity_check = [('ok',)]`.
  - Columns on `users`: `['id', 'organization_id', 'email', 'full_name', 'role', 'is_active', 'created_at', 'updated_at', 'password_hash']`.
  - Observed live row counts: `projects=25`, `prediction_history=36`, `simulation_history=10`, `uploaded_datasets=6`, `imported_records=60`, `organizations=0`, `users=0`, `project_assignments=0`, `audit_events=0`. *(Bootstrap has intentionally not been forced onto `sitesense.db` yet so the administrator can choose production/demo credentials via `python -m backend.bootstrap_admin --interactive`.)*
  - Verified SHA-256 hash invariance before and after running `python -m pytest -v`:
    - Before: `227B0CDB213D23C30BA1812F842F07432A41B5FA9E93626C5DABDCD6B02B889C`
    - After: `227B0CDB213D23C30BA1812F842F07432A41B5FA9E93626C5DABDCD6B02B889C` (`HASH_UNCHANGED=True`)

---

## 2. Files Created & Modified

### Created
- `alembic/versions/0003_identity_auth.py` — Additive Alembic migration adding `users.password_hash`.
- `backend/services/auth_service.py` — Argon2id hashing/verification (`pwdlib[argon2]`), timing-equalized unknown-email handling, PyJWT token generation/decoding, `authenticate_user`, `get_assigned_project_ids`.
- `backend/services/audit_service.py` — `record_audit_event()` helper recording authentication, user management, project CRUD, and assignment actions in `audit_events`.
- `backend/dependencies.py` — `get_current_user` (HttpOnly cookie + double-submit `X-CSRF-Token`, Bearer fallback, DB active status check), `require_admin`, `require_project_manager`, `verify_project_access`, `require_project_access`.
- `backend/bootstrap_admin.py` — Controlled one-time initial Organization + `ADMIN` CLI (`--interactive` or env vars), raising `BootstrapAlreadyCompletedError` if an Admin already exists.
- `backend/api/auth.py` — `POST /api/auth/login`, `POST /api/auth/logout`, `GET /api/auth/me`.
- `backend/api/admin.py` — `GET/POST /api/admin/users`, `GET/PATCH /api/admin/users/{user_id}`, `POST /api/admin/users/{user_id}/deactivate`, `GET/POST/DELETE /api/admin/projects/{project_id}/assignments`.
- `frontend/src/context/AuthContext.jsx` & `frontend/src/context/useAuth.js` — React auth state loaded from `/api/auth/me`, handling 401 expiry events cleanly without storing tokens in `localStorage`/`sessionStorage`.
- `frontend/src/components/ProtectedRoute.jsx` — Auth & role gate redirecting unauthenticated sessions to `/login` and showing access-restricted fallback for unauthorized roles.
- `frontend/src/pages/Login.jsx`, `frontend/src/pages/AdminUsers.jsx`, `frontend/src/pages/AdminAssignments.jsx`, `frontend/src/pages/PlaceholderPage.jsx`.
- `tests/test_auth_rbac_assignments.py` — 15 isolated tests covering auth, security tokens, RBAC, assignments, cross-org isolation, audit events, frontend route guards, and Alembic `0003` downgrade/upgrade.
- `docs/AUTHENTICATION_AND_RBAC.md` & `docs/MILESTONE_1_2_REPORT.md`.

### Modified
- `requirements.txt`, `.env.example`, `backend/config.py`, `backend/models_db.py`, `backend/schemas.py`, `backend/main.py`.
- Protected existing routers: `backend/api/projects.py`, `backend/api/dashboard.py`, `backend/api/predictions.py`, `backend/api/simulation.py`, `backend/api/insights.py`, `backend/api/shap_api.py`, `backend/api/ingestion.py`.
- Frontend navigation/auth wiring: `frontend/src/services/api.js`, `frontend/src/layouts/Sidebar.jsx`, `frontend/src/layouts/TopBar.jsx`, `frontend/src/layouts/MainLayout.jsx`, `frontend/src/pages/Projects.jsx`, `frontend/src/App.jsx`.
- Isolated existing API suite: `tests/test_backend_api.py` (converted from live `sitesense.db` hits to an isolated `tmp_path` DB with bootstrapped Admin cookie+CSRF client).
- Updated docs: `docs/API_CONTRACTS.md`, `docs/ARCHITECTURE.md`, `docs/DATA_DICTIONARY.md`, `PROJECT_CONTEXT_SUMMARY.md`.

---

## 3. Automated Checks & Exact Results

| Command | Result | Scope & Details |
|---|---|---|
| `python -m pytest -v` | **35 passed, 1 warning, 0 errors** (`17.54s`, exit `0`) | Runs `test_auth_rbac_assignments.py` (15), `test_backend_api.py` (14), `test_database_migrations.py` (6), all against isolated `tmp_path` SQLite DBs. Verified `sitesense.db` SHA-256 unchanged. |
| `cd frontend; npm run lint` | **0 errors in M1.2 files**; **12 problems (10 errors, 2 warnings)** overall (exit `1`) | All newly added/updated M1.2 frontend files (`AuthContext.jsx`, `useAuth.js`, `ProtectedRoute.jsx`, `Login.jsx`, `AdminUsers.jsx`, `AdminAssignments.jsx`, `PlaceholderPage.jsx`, `Sidebar.jsx`, `TopBar.jsx`, `MainLayout.jsx`, `Projects.jsx`, `App.jsx`, `api.js`) pass ESLint cleanly. The 10 errors and 2 warnings are solely in untouched pre-existing M0 files (`EmptyState.jsx`, `ProjectForm.jsx`, `AIInsights.jsx`, `Dashboard.jsx`, `ExplainableAI.jsx`, `Predictions.jsx`, `ProjectDetail.jsx`, `Simulation.jsx`). |
| `cd frontend; npm run build` | **Passed** (exit `0`) | `vite build` transformed 2550 modules in `1.48s` cleanly into `frontend/dist/`. |
| `python -m alembic current` | `0003_identity_auth (head)` | Confirmed against `d:\SiteSense_R\sitesense.db`. |

---

## 4. Remaining Limitations & Notes
- **Frontend DOM Test Runner Not Installed:** `frontend/package.json` contains Vite + ESLint without Vitest/Playwright, so React protected route behavior is verified via ESLint + Vite production build + contract assertions in `test_frontend_protected_route_and_security_contract` (not headless browser click-through in M1.2).
- **Pre-existing ESLint Errors & Legacy UI Pages:** Untouched MVP files (`ProjectForm.jsx`, `Dashboard.jsx`, `Predictions.jsx`, `ExplainableAI.jsx`, etc.) were intentionally preserved out of M1.2 scope and retain their pre-existing lint errors.
- **PostgreSQL Live Server Verification:** Remains untested because the local `postgresql-x64-17` service is stopped with no provisioned credentials.

---

## 5. Recommendation for Milestone 1.3
Proceed next with **Milestone 1.3 — Admin Project Setup, Baselines, Calendars & Activity Dependency Management**:
1. Add Admin CRUD endpoints for `working_calendars`, `project_baselines`, `activities`, and `activity_dependencies` (wired to `validate_and_create_dependency()`).
2. Split `frontend/src/components/ProjectForm.jsx` into Admin project setup vs. calculated read-only schedule/budget summaries per `docs/ADMIN_PROJECT_SETUP_SPEC.md` (clearing the pre-existing `ProjectForm.jsx` lint error in the process).
3. Update `sitesense.db` initial Admin setup via `python -m backend.bootstrap_admin --interactive` when preparing live demonstrations.
