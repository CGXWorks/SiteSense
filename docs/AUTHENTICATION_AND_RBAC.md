# SiteSense Authentication, RBAC & Project Assignment Guide (Milestone 1.2)

**Effective Revision:** Alembic `0003_identity_auth`  
**Scope:** Authentication flow, Argon2id password security, HttpOnly JWT + CSRF sessions, initial Admin bootstrap, role permissions, organization/project assignment enforcement, and security configuration.

---

## 1. Identity Scope & Account Creation
- **Email Uniqueness:** User email addresses are normalized to lowercase (`normalize_email()`) and enforced **globally unique** (`users.email` unique index) so login requires only `email` and `password` without exposing organization slugs on the login form.
- **Supported Roles:** Validated server-side against `"ADMIN"` and `"PROJECT_MANAGER"`.
- **Password Storage:** Hashed with `pwdlib[argon2]` (`Argon2Hasher`). Plain-text passwords are never stored, logged, or returned in API schemas. Unknown emails trigger a dummy constant-work Argon2id verification to mitigate email enumeration timing side-channels.
- **No Public Registration:** No open `/register` endpoint exists. The first Admin is provisioned via the controlled bootstrap tool; subsequent Project Managers (and additional organization Admins if authorized) are created solely by an organization Admin via `POST /api/admin/users`.

---

## 2. Controlled Initial Admin Bootstrap Procedure

Run `python -m backend.bootstrap_admin` after applying Alembic migrations (`python -m alembic upgrade head`):

### Option A: Interactive terminal prompt (recommended locally)
```powershell
python -m backend.bootstrap_admin --interactive
```

### Option B: Environment variables (CI / automated provisioning)
```powershell
$env:SITESENSE_BOOTSTRAP_ORG_NAME = "SiteSense Construction"
$env:SITESENSE_BOOTSTRAP_ADMIN_NAME = "Primary Admin"
$env:SITESENSE_BOOTSTRAP_ADMIN_EMAIL = "admin@yourorg.com"
$env:SITESENSE_BOOTSTRAP_ADMIN_PASSWORD = "<strong-password-min-8-chars>"
python -m backend.bootstrap_admin
```

- **Duplicate Guard:** `bootstrap_initial_admin()` checks for any existing `User` with `role == "ADMIN"` and raises `BootstrapAlreadyCompletedError` (exit code `1`), disabling repeat initial setup automatically.
- **Legacy Project Adoption:** Any pre-existing `projects` rows where `organization_id IS NULL` are adopted into the newly created initial `Organization`, and the action is logged in `audit_events` (`ADMIN_BOOTSTRAPPED`).

---

## 3. Authentication & Browser Session Flow

1. **Login (`POST /api/auth/login`):**
   - Verifies email + password against `users.password_hash` and confirms `users.is_active == True`.
   - Failed attempts (unknown email, bad password, or inactive account) return `401` with the identical generic detail `"Invalid email or password."`.
   - On success, issues an `HS256` JWT signed with `JWT_SECRET_KEY` containing `sub` (user ID), `iss`, `aud`, `iat`, and `exp`, and sets two cookies:
     - `sitesense_access_token`: `HttpOnly`, configurable `SameSite` (`lax`), `Secure` in production.
     - `sitesense_csrf_token`: Readable double-submit CSRF cookie (sent back by Axios in the `X-CSRF-Token` header on state-changing requests).
   - No tokens are stored in browser `localStorage` or `sessionStorage`.

2. **Per-Request Verification (`get_current_user` in `backend/dependencies.py`):**
   - Extracts the JWT from the `HttpOnly` cookie (or `Authorization: Bearer ...` header for non-browser automated clients).
   - For cookie-authenticated unsafe methods (`POST`, `PUT`, `PATCH`, `DELETE`), enforces `X-CSRF-Token` constant-time equality against `sitesense_csrf_token` (`403` on mismatch).
   - Validates signature, `exp`, `iss`, `aud`, and integer `sub`, then **reloads the `User` from the database** to verify current `role`, `is_active`, and `organization_id`. Deactivating a user invalidates all active tokens immediately.

3. **Current User (`GET /api/auth/me`) & Logout (`POST /api/auth/logout`):**
   - `/api/auth/me` returns sanitized user identity and `assigned_project_ids`.
   - `/api/auth/logout` requires authentication + valid CSRF token on cookie auth, logs `USER_LOGOUT` in `audit_events`, and clears both cookies.

---

## 4. Role Permissions Matrix

| Capability / Endpoint | Admin (`ADMIN`) | Project Manager (`PROJECT_MANAGER`) | Unauthenticated |
|---|---|---|---|
| `POST /api/auth/login` | Allowed | Allowed | Allowed |
| `GET /api/auth/me`, `POST /api/auth/logout` | Allowed | Allowed | `401` |
| `GET/POST/PATCH /api/admin/users*`, `/deactivate` | Allowed (own org) | `403` | `401` |
| `GET/POST/DELETE /api/admin/projects/{id}/assignments*` | Allowed (own org) | `403` | `401` |
| `GET /api/projects` | All org projects | Active assigned projects only | `401` |
| `GET /api/projects/{id}` | Own org project | Assigned project only (`403` otherwise) | `401` |
| `POST /api/projects`, `DELETE /api/projects/{id}` | Allowed (own org) | `403` | `401` |
| `PUT /api/projects/{id}` | All allowed schema fields | Operational fields on assigned project only; Admin fields (`name`, `location`, `project_manager`, `planned_start`, `planned_completion`, `total_workforce`, `budget`, `status`, `risk_level`) -> `403` | `401` |
| `GET /api/dashboard/*` | Own org aggregate | Assigned projects aggregate | `401` |
| `POST /api/predictions/predict`, `POST /api/simulation/simulate`, `GET /api/insights/{id}`, `GET /api/shap/{id}` | Own org projects | Assigned projects only (`403` unassigned) | `401` |
| `POST /api/predictions/train`, `POST /api/ingestion/*` | Allowed | `403` | `401` |

Cross-organization access (`user.organization_id != target.organization_id`) is rejected with `403`.

---

## 5. Security & Environment Variables

Configured centrally in `backend/config.py` (see `.env.example` for placeholders):

| Variable | Default (Dev) | Purpose |
|---|---|---|
| `DATABASE_URL` | `sqlite:///./sitesense.db` | SQLAlchemy DB connection string (`sqlite` or `postgresql+psycopg://`) |
| `ENVIRONMENT` | `development` | Set to `production` to require `JWT_SECRET_KEY` and default `COOKIE_SECURE=true` |
| `JWT_SECRET_KEY` | Ephemeral dev CSPRNG (if unset in dev) | Signing secret (`>=32` chars); **raises `RuntimeError` in production if missing/placeholder** |
| `JWT_ALGORITHM` | `HS256` | JWT signing algorithm |
| `JWT_EXPIRE_MINUTES` | `60` | Access token and cookie lifetime |
| `JWT_ISSUER` / `JWT_AUDIENCE` | `sitesense-api` / `sitesense-web` | Claim validation constraints |
| `AUTH_COOKIE_NAME` / `CSRF_COOKIE_NAME` | `sitesense_access_token` / `sitesense_csrf_token` | Auth and CSRF cookie names |
| `COOKIE_SECURE` / `COOKIE_SAMESITE` | `false` (dev), `true` (prod) / `lax` | Browser cookie transport policy |
| `CORS_ALLOWED_ORIGINS` | `http://localhost:5173,http://127.0.0.1:5173` | Allowed frontend origins with `allow_credentials=True` |

---

## 6. Migration Commands (Alembic `0003_identity_auth`)
```powershell
python -m alembic current
python -m alembic upgrade head
```
To test downgrade safely on an **isolated copy** (never on production data):
```powershell
python -m alembic downgrade 0002_m1_1_foundation
```
