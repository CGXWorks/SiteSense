"""
Milestone 1.2 Automated Tests: Authentication, RBAC, and Project Assignment Management.
All tests execute against isolated temporary SQLite databases and never modify `sitesense.db`.
"""
import os
from datetime import datetime, timedelta, timezone
from pathlib import Path

import jwt
import pytest
from fastapi.testclient import TestClient

import backend.database as db_module
from backend.bootstrap_admin import BootstrapAlreadyCompletedError, bootstrap_initial_admin
from backend.config import (
    get_auth_cookie_name,
    get_csrf_cookie_name,
    get_jwt_algorithm,
    get_jwt_audience,
    get_jwt_issuer,
    get_jwt_secret_key,
)
from backend.db_migrations import adopt_and_upgrade
from backend.main import app
from backend.models_db import AuditEvent, Organization, Project, ProjectAssignment, User
from backend.services.auth_service import hash_password


def _make_client_factory(app_instance):
    return TestClient(app_instance)


def _login_and_attach_csrf(client: TestClient, email: str, password: str):
    res = client.post("/api/auth/login", json={"email": email, "password": password})
    if res.status_code == 200:
        csrf = client.cookies.get(get_csrf_cookie_name())
        if csrf:
            client.headers["X-CSRF-Token"] = csrf
    return res


@pytest.fixture()
def isolated_env(tmp_path):
    """Set up an isolated SQLite DB, Alembic schema, two organizations, users, and projects."""
    db_file = tmp_path / "m1_2_auth_rbac.db"
    iso_url = f"sqlite:///{db_file.resolve().as_posix()}"

    prev_db_url = os.environ.get("DATABASE_URL")
    prev_secret = os.environ.get("JWT_SECRET_KEY")
    os.environ["DATABASE_URL"] = iso_url
    os.environ["JWT_SECRET_KEY"] = "isolated-pytest-jwt-secret-key-at-least-32bytes"
    db_module.configure_database(iso_url)

    try:
        # Apply full Alembic migration history cleanly on temp DB
        adopt_and_upgrade(iso_url)

        db = db_module.get_db_session()
        try:
            org1, admin1 = bootstrap_initial_admin(
                db,
                email="admin1@org1.example",
                password="Admin1StrongPassword!",
                full_name="Org1 Administrator",
                org_name="Org1 Engineering",
            )

            pm1 = User(
                organization_id=org1.id,
                full_name="PM One",
                email="pm1@org1.example",
                password_hash=hash_password("Pm1StrongPassword!"),
                role="PROJECT_MANAGER",
                is_active=True,
            )
            pm2 = User(
                organization_id=org1.id,
                full_name="PM Two",
                email="pm2@org1.example",
                password_hash=hash_password("Pm2StrongPassword!"),
                role="PROJECT_MANAGER",
                is_active=True,
            )
            inactive_pm = User(
                organization_id=org1.id,
                full_name="Inactive PM",
                email="inactive@org1.example",
                password_hash=hash_password("InactivePassword!"),
                role="PROJECT_MANAGER",
                is_active=False,
            )

            org2 = Organization(name="Org2 Builders", slug="org2-builders")
            db.add(org2)
            db.flush()

            admin2 = User(
                organization_id=org2.id,
                full_name="Org2 Administrator",
                email="admin2@org2.example",
                password_hash=hash_password("Admin2StrongPassword!"),
                role="ADMIN",
                is_active=True,
            )
            pm_org2 = User(
                organization_id=org2.id,
                full_name="Org2 PM",
                email="pm@org2.example",
                password_hash=hash_password("Org2PmPassword!"),
                role="PROJECT_MANAGER",
                is_active=True,
            )

            db.add_all([pm1, pm2, inactive_pm, admin2, pm_org2])
            db.flush()

            p1 = Project(
                organization_id=org1.id,
                created_by=admin1.id,
                name="Org1 Highway Bridge",
                location="Pune",
                project_manager="PM One",
                planned_start="2025-01-01",
                planned_completion="2025-12-31",
                actual_progress=40.0,
                planned_progress=50.0,
                total_workforce=100,
                available_workforce=85,
                equipment_availability=88.0,
                material_availability=82.0,
                weather_condition="Good",
                budget=12000000.0,
                status="Active",
                risk_level="Medium",
            )
            p2 = Project(
                organization_id=org1.id,
                created_by=admin1.id,
                name="Org1 Solar Annex",
                location="Nagpur",
                project_manager="PM Two",
                planned_start="2025-02-01",
                planned_completion="2026-01-31",
                actual_progress=25.0,
                planned_progress=30.0,
                total_workforce=60,
                available_workforce=55,
                equipment_availability=90.0,
                material_availability=91.0,
                weather_condition="Fair",
                budget=8000000.0,
                status="Active",
                risk_level="Low",
            )
            p_org2 = Project(
                organization_id=org2.id,
                created_by=admin2.id,
                name="Org2 Metro Depot",
                location="Surat",
                project_manager="Org2 PM",
                planned_start="2025-03-01",
                planned_completion="2026-03-01",
                actual_progress=15.0,
                planned_progress=20.0,
                total_workforce=140,
                available_workforce=120,
                equipment_availability=80.0,
                material_availability=78.0,
                weather_condition="Good",
                budget=25000000.0,
                status="Active",
                risk_level="Low",
            )
            db.add_all([p1, p2, p_org2])
            db.flush()

            # Assign PM1 -> P1, PM2 -> P2, PM_Org2 -> P_Org2
            a1 = ProjectAssignment(
                project_id=p1.id,
                user_id=pm1.id,
                assignment_role="PROJECT_MANAGER",
                is_active=True,
            )
            a2 = ProjectAssignment(
                project_id=p2.id,
                user_id=pm2.id,
                assignment_role="PROJECT_MANAGER",
                is_active=True,
            )
            a_org2 = ProjectAssignment(
                project_id=p_org2.id,
                user_id=pm_org2.id,
                assignment_role="PROJECT_MANAGER",
                is_active=True,
            )
            db.add_all([a1, a2, a_org2])
            db.commit()

            ctx = {
                "org1_id": org1.id,
                "org2_id": org2.id,
                "admin1_id": admin1.id,
                "admin2_id": admin2.id,
                "pm1_id": pm1.id,
                "pm2_id": pm2.id,
                "inactive_pm_id": inactive_pm.id,
                "pm_org2_id": pm_org2.id,
                "p1_id": p1.id,
                "p2_id": p2.id,
                "p_org2_id": p_org2.id,
                "a1_id": a1.id,
            }
        finally:
            db.close()

        with TestClient(app) as base_client:
            yield ctx, base_client
    finally:
        db_module.engine.dispose()
        if prev_db_url is None:
            os.environ.pop("DATABASE_URL", None)
        else:
            os.environ["DATABASE_URL"] = prev_db_url
        if prev_secret is None:
            os.environ.pop("JWT_SECRET_KEY", None)
        else:
            os.environ["JWT_SECRET_KEY"] = prev_secret
        db_module.configure_database(prev_db_url)


# 1. Successful Admin login
def test_admin_login_and_me(isolated_env):
    ctx, _ = isolated_env
    with _make_client_factory(app) as client:
        res = _login_and_attach_csrf(client, "admin1@org1.example", "Admin1StrongPassword!")
        assert res.status_code == 200, res.text
        data = res.json()
        assert data["email"] == "admin1@org1.example"
        assert data["role"] == "ADMIN"
        assert data["organization_id"] == ctx["org1_id"]
        assert "password_hash" not in data

        # HttpOnly auth cookie set
        assert get_auth_cookie_name() in client.cookies
        assert get_csrf_cookie_name() in client.cookies

        me_res = client.get("/api/auth/me")
        assert me_res.status_code == 200
        assert me_res.json()["id"] == ctx["admin1_id"]


# 2. Successful Project Manager login
def test_project_manager_login_and_assigned_ids(isolated_env):
    ctx, _ = isolated_env
    with _make_client_factory(app) as client:
        res = _login_and_attach_csrf(client, "pm1@org1.example", "Pm1StrongPassword!")
        assert res.status_code == 200
        data = res.json()
        assert data["role"] == "PROJECT_MANAGER"
        assert data["assigned_project_ids"] == [ctx["p1_id"]]


# 3 & 4. Invalid password & unknown email produce identical generic 401 message
def test_invalid_password_and_unknown_email(isolated_env):
    _, _ = isolated_env
    with _make_client_factory(app) as client:
        bad_pw = client.post(
            "/api/auth/login",
            json={"email": "admin1@org1.example", "password": "WrongPassword!"},
        )
        unknown = client.post(
            "/api/auth/login",
            json={"email": "doesnotexist@org1.example", "password": "WrongPassword!"},
        )
        assert bad_pw.status_code == 401
        assert unknown.status_code == 401
        assert bad_pw.json()["detail"] == unknown.json()["detail"]


# 5. Inactive account rejected at login AND after deactivation while holding token
def test_inactive_account_rejected(isolated_env):
    ctx, _ = isolated_env
    with _make_client_factory(app) as client:
        res = client.post(
            "/api/auth/login",
            json={"email": "inactive@org1.example", "password": "InactivePassword!"},
        )
        assert res.status_code == 401

    # Existing session invalidated immediately when user is deactivated in DB
    with _make_client_factory(app) as pm_client, _make_client_factory(app) as admin_client:
        assert _login_and_attach_csrf(pm_client, "pm2@org1.example", "Pm2StrongPassword!").status_code == 200
        assert pm_client.get("/api/auth/me").status_code == 200

        assert _login_and_attach_csrf(admin_client, "admin1@org1.example", "Admin1StrongPassword!").status_code == 200
        deact = admin_client.post(f"/api/admin/users/{ctx['pm2_id']}/deactivate")
        assert deact.status_code == 200
        assert deact.json()["is_active"] is False

        # PM2's still-unexpired cookie token is rejected because DB shows is_active=False
        after = pm_client.get("/api/auth/me")
        assert after.status_code == 401


# 6. Expired JWT rejected
def test_expired_jwt_rejected(isolated_env):
    ctx, _ = isolated_env
    now = datetime.now(timezone.utc)
    expired_token = jwt.encode(
        {
            "sub": str(ctx["admin1_id"]),
            "iss": get_jwt_issuer(),
            "aud": get_jwt_audience(),
            "iat": now - timedelta(hours=2),
            "exp": now - timedelta(minutes=5),
        },
        get_jwt_secret_key(),
        algorithm=get_jwt_algorithm(),
    )
    with _make_client_factory(app) as client:
        res = client.get("/api/auth/me", headers={"Authorization": f"Bearer {expired_token}"})
        assert res.status_code == 401
        assert "expired" in res.json()["detail"].lower()


# 7. Invalid JWT signature rejected
def test_invalid_jwt_signature_rejected(isolated_env):
    ctx, _ = isolated_env
    now = datetime.now(timezone.utc)
    forged_token = jwt.encode(
        {
            "sub": str(ctx["admin1_id"]),
            "iss": get_jwt_issuer(),
            "aud": get_jwt_audience(),
            "iat": now,
            "exp": now + timedelta(minutes=30),
        },
        "completely-wrong-signing-secret-key-forged-token",
        algorithm=get_jwt_algorithm(),
    )
    with _make_client_factory(app) as client:
        res = client.get("/api/auth/me", headers={"Authorization": f"Bearer {forged_token}"})
        assert res.status_code == 401


# 8. Missing authentication blocked across protected endpoints
def test_missing_authentication_rejected(isolated_env):
    ctx, _ = isolated_env
    with _make_client_factory(app) as client:
        for method, path in [
            ("GET", "/api/auth/me"),
            ("GET", "/api/projects"),
            ("GET", f"/api/projects/{ctx['p1_id']}"),
            ("GET", "/api/dashboard/stats"),
            ("GET", "/api/admin/users"),
            ("GET", "/api/predictions/history"),
            ("GET", f"/api/insights/{ctx['p1_id']}"),
            ("GET", "/api/shap/global/importance"),
        ]:
            res = client.request(method, path)
            assert res.status_code == 401, f"{method} {path} returned {res.status_code}"


# 9 & 17. Admin-only endpoint enforcement & PM cannot create Admin users
def test_admin_only_endpoints_reject_project_manager(isolated_env):
    ctx, _ = isolated_env
    with _make_client_factory(app) as pm_client:
        assert _login_and_attach_csrf(pm_client, "pm1@org1.example", "Pm1StrongPassword!").status_code == 200

        # Cannot list or create users (especially ADMIN users)
        assert pm_client.get("/api/admin/users").status_code == 403
        create_admin_res = pm_client.post(
            "/api/admin/users",
            json={
                "full_name": "Rogue Admin",
                "email": "rogue@org1.example",
                "password": "RoguePassword123!",
                "role": "ADMIN",
            },
        )
        assert create_admin_res.status_code == 403

        # Cannot manage assignments, create/delete projects, or ingest/retrain
        assert pm_client.get(f"/api/admin/projects/{ctx['p1_id']}/assignments").status_code == 403
        assert pm_client.post(
            f"/api/admin/projects/{ctx['p1_id']}/assignments",
            json={"user_id": ctx["pm1_id"], "assignment_role": "PROJECT_MANAGER"},
        ).status_code == 403
        assert pm_client.delete(f"/api/projects/{ctx['p1_id']}").status_code == 403
        assert pm_client.post(
            "/api/projects",
            json={
                "name": "Unauthorized Build",
                "location": "Delhi",
                "project_manager": "PM One",
                "planned_start": "2025-01-01",
                "planned_completion": "2025-12-31",
            },
        ).status_code == 403
        assert pm_client.post("/api/predictions/train").status_code == 403


# 10 & 11 & 12. PM endpoint enforcement, project visibility & direct access to unassigned project ID
def test_project_manager_visibility_and_field_restrictions(isolated_env):
    ctx, _ = isolated_env
    with _make_client_factory(app) as pm_client:
        assert _login_and_attach_csrf(pm_client, "pm1@org1.example", "Pm1StrongPassword!").status_code == 200

        # Sees ONLY assigned project P1 in list and dashboard
        projs = pm_client.get("/api/projects").json()
        assert [p["id"] for p in projs] == [ctx["p1_id"]]

        stats = pm_client.get("/api/dashboard/stats").json()
        assert stats["total_projects"] == 1

        # Can read assigned project P1
        assert pm_client.get(f"/api/projects/{ctx['p1_id']}").status_code == 200

        # Denied direct access to unassigned P2 (same org) across endpoints
        assert pm_client.get(f"/api/projects/{ctx['p2_id']}").status_code == 403
        assert pm_client.put(f"/api/projects/{ctx['p2_id']}", json={"actual_progress": 55.0}).status_code == 403
        assert pm_client.get(f"/api/insights/{ctx['p2_id']}").status_code == 403
        assert pm_client.get(f"/api/shap/{ctx['p2_id']}").status_code == 403
        assert pm_client.post("/api/predictions/predict", json={"project_id": ctx["p2_id"]}).status_code == 403
        assert pm_client.post(
            "/api/simulation/simulate",
            json={
                "project_id": ctx["p2_id"],
                "workforce_availability": 90.0,
                "equipment_availability": 90.0,
                "material_availability": 90.0,
            },
        ).status_code == 403

        # Mass-assignment / Admin-only field modification blocked on assigned P1
        admin_field_attempt = pm_client.put(
            f"/api/projects/{ctx['p1_id']}",
            json={"budget": 99999999.0, "actual_progress": 45.0},
        )
        assert admin_field_attempt.status_code == 403

        # Allowed operational update on assigned P1 succeeds
        allowed_update = pm_client.put(
            f"/api/projects/{ctx['p1_id']}",
            json={"actual_progress": 45.0, "weather_condition": "Good"},
        )
        assert allowed_update.status_code == 200
        assert allowed_update.json()["actual_progress"] == 45.0


# 13. Cross-organization access denial
def test_cross_organization_access_denied(isolated_env):
    ctx, _ = isolated_env
    with _make_client_factory(app) as admin2_client:
        assert _login_and_attach_csrf(admin2_client, "admin2@org2.example", "Admin2StrongPassword!").status_code == 200

        # Org2 Admin sees only Org2 projects
        org2_projs = admin2_client.get("/api/projects").json()
        assert [p["id"] for p in org2_projs] == [ctx["p_org2_id"]]

        # Cannot access Org1 projects, users, or assign Org2 user to Org1 project
        assert admin2_client.get(f"/api/projects/{ctx['p1_id']}").status_code == 403
        assert admin2_client.get(f"/api/admin/users/{ctx['pm1_id']}").status_code == 403
        assert admin2_client.get(f"/api/admin/projects/{ctx['p1_id']}/assignments").status_code == 403
        assert admin2_client.post(
            f"/api/admin/projects/{ctx['p2_id']}/assignments",
            json={"user_id": ctx["pm_org2_id"], "assignment_role": "PROJECT_MANAGER"},
        ).status_code == 403
        # Cannot even assign Org1 user to Org2 project
        assert admin2_client.post(
            f"/api/admin/projects/{ctx['p_org2_id']}/assignments",
            json={"user_id": ctx["pm1_id"], "assignment_role": "PROJECT_MANAGER"},
        ).status_code == 403


# 14 & 15. Duplicate assignment prevention & inactive PM assignment rejection
def test_assignment_constraints_and_lifecycle(isolated_env):
    ctx, _ = isolated_env
    with _make_client_factory(app) as admin1_client:
        assert _login_and_attach_csrf(admin1_client, "admin1@org1.example", "Admin1StrongPassword!").status_code == 200

        # Duplicate active assignment PM1 -> P1 rejected with 409
        dup = admin1_client.post(
            f"/api/admin/projects/{ctx['p1_id']}/assignments",
            json={"user_id": ctx["pm1_id"], "assignment_role": "PROJECT_MANAGER"},
        )
        assert dup.status_code == 409

        # Inactive PM assignment rejected with 400
        inact = admin1_client.post(
            f"/api/admin/projects/{ctx['p1_id']}/assignments",
            json={"user_id": ctx["inactive_pm_id"], "assignment_role": "PROJECT_MANAGER"},
        )
        assert inact.status_code == 400

        # Remove assignment and verify PM1 loses access, then re-assign cleanly
        rem = admin1_client.delete(
            f"/api/admin/projects/{ctx['p1_id']}/assignments/{ctx['a1_id']}"
        )
        assert rem.status_code == 200
        assert rem.json()["id"] == ctx["a1_id"]

        listed = admin1_client.get(f"/api/admin/projects/{ctx['p1_id']}/assignments").json()
        matching = [a for a in listed if a["id"] == ctx["a1_id"]]
        assert len(matching) == 1 and matching[0]["is_active"] is False

    with _make_client_factory(app) as pm1_client:
        assert _login_and_attach_csrf(pm1_client, "pm1@org1.example", "Pm1StrongPassword!").status_code == 200
        assert pm1_client.get(f"/api/projects/{ctx['p1_id']}").status_code == 403

    # Re-assign PM1 -> P1 cleanly
    with _make_client_factory(app) as admin1_client:
        assert _login_and_attach_csrf(admin1_client, "admin1@org1.example", "Admin1StrongPassword!").status_code == 200
        reassigned = admin1_client.post(
            f"/api/admin/projects/{ctx['p1_id']}/assignments",
            json={"user_id": ctx["pm1_id"], "assignment_role": "PROJECT_MANAGER"},
        )
        assert reassigned.status_code == 201
        assert reassigned.json()["is_active"] is True


# 16. Admin user creation, duplicate email prevention, audit trail, & bootstrap guard
def test_admin_user_creation_audit_and_bootstrap_guard(isolated_env):
    ctx, _ = isolated_env
    with _make_client_factory(app) as admin1_client:
        assert _login_and_attach_csrf(admin1_client, "admin1@org1.example", "Admin1StrongPassword!").status_code == 200

        created = admin1_client.post(
            "/api/admin/users",
            json={
                "full_name": "New Site PM",
                "email": "NewPM@Org1.Example ",
                "password": "NewPmStrongPassword!",
                "role": "PROJECT_MANAGER",
            },
        )
        assert created.status_code == 201, created.text
        body = created.json()
        assert body["email"] == "newpm@org1.example"
        assert body["organization_id"] == ctx["org1_id"]
        assert "password_hash" not in body

        # Duplicate email blocked with 409
        dup = admin1_client.post(
            "/api/admin/users",
            json={
                "full_name": "Duplicate PM",
                "email": "newpm@org1.example",
                "password": "AnotherPassword123!",
                "role": "PROJECT_MANAGER",
            },
        )
        assert dup.status_code == 409

    # New PM can log in and audit_events recorded USER_CREATED
    with _make_client_factory(app) as new_pm_client:
        assert _login_and_attach_csrf(new_pm_client, "newpm@org1.example", "NewPmStrongPassword!").status_code == 200

    db = db_module.get_db_session()
    try:
        user_events = db.query(AuditEvent).filter(AuditEvent.action == "USER_CREATED").all()
        assert len(user_events) >= 1
        with pytest.raises(BootstrapAlreadyCompletedError):
            bootstrap_initial_admin(
                db,
                email="second-admin@org1.example",
                password="SecondAdminPassword!",
                full_name="Duplicate Initial Admin",
            )
    finally:
        db.close()


# 18. Logout & CSRF protection
def test_logout_and_csrf_protection(isolated_env):
    _, _ = isolated_env
    with _make_client_factory(app) as client:
        res = client.post(
            "/api/auth/login",
            json={"email": "admin1@org1.example", "password": "Admin1StrongPassword!"},
        )
        assert res.status_code == 200
        assert client.get("/api/auth/me").status_code == 200

        # Cookie-auth state-changing call without X-CSRF-Token must fail with 403
        no_csrf = client.post("/api/auth/logout")
        assert no_csrf.status_code == 403

        # With valid X-CSRF-Token, logout succeeds and clears cookie
        csrf = client.cookies.get(get_csrf_cookie_name())
        ok_logout = client.post("/api/auth/logout", headers={"X-CSRF-Token": csrf})
        assert ok_logout.status_code == 200
        assert not client.cookies.get(get_auth_cookie_name())

        # Subsequent call is rejected with 401
        assert client.get("/api/auth/me").status_code == 401


# 19. Protected frontend route & cookie/CSRF wiring contract check
def test_frontend_protected_route_and_security_contract():
    repo_root = Path(__file__).resolve().parent.parent
    app_jsx = (repo_root / "frontend" / "src" / "App.jsx").read_text(encoding="utf-8")
    protected_route = (repo_root / "frontend" / "src" / "components" / "ProtectedRoute.jsx").read_text(encoding="utf-8")
    api_js = (repo_root / "frontend" / "src" / "services" / "api.js").read_text(encoding="utf-8")
    auth_ctx = (repo_root / "frontend" / "src" / "context" / "AuthContext.jsx").read_text(encoding="utf-8")

    sidebar_jsx = (repo_root / "frontend" / "src" / "layouts" / "Sidebar.jsx").read_text(encoding="utf-8")

    # Protected route guards unauthenticated users & restricts roles
    assert 'Navigate to="/login"' in protected_route
    assert "allowedRoles" in protected_route
    assert "<ProtectedRoute>" in app_jsx
    assert "<MainLayout />" in app_jsx
    assert "allowedRoles={['ADMIN']}" in app_jsx
    assert "allowedRoles={['PROJECT_MANAGER']}" in app_jsx

    # Role-aware sidebar items exclude Admin links from PM menu
    assert "ADMIN_NAV_ITEMS" in sidebar_jsx
    assert "PM_NAV_ITEMS" in sidebar_jsx
    assert "'/admin/users'" in sidebar_jsx
    assert "'/admin/assignments'" in sidebar_jsx
    assert "'/admin/daily-reports'" in sidebar_jsx
    assert "'/daily-reports'" in sidebar_jsx
    assert "'/daily-reports/history'" in sidebar_jsx

    # Cookie + CSRF client config, no localStorage/sessionStorage token persistence
    assert "withCredentials: true" in api_js
    assert "X-CSRF-Token" in api_js
    assert "localStorage" not in api_js and "sessionStorage" not in api_js
    assert "localStorage" not in auth_ctx and "sessionStorage" not in auth_ctx


# 20. Alembic 0003 downgrade & re-upgrade safety on isolated copy
def test_alembic_0003_downgrade_and_upgrade_isolated(tmp_path):
    db_file = tmp_path / "downgrade_0003.db"
    iso_url = f"sqlite:///{db_file.resolve().as_posix()}"
    from alembic import command
    from sqlalchemy import inspect

    cfg = None
    from backend.db_migrations import build_alembic_config
    cfg = build_alembic_config(iso_url)
    command.upgrade(cfg, "head")

    eng = db_module.create_configured_engine(iso_url)
    try:
        cols_up = {c["name"] for c in inspect(eng).get_columns("users")}
        assert "password_hash" in cols_up

        command.downgrade(cfg, "0002_m1_1_foundation")
        cols_down = {c["name"] for c in inspect(eng).get_columns("users")}
        assert "password_hash" not in cols_down

        command.upgrade(cfg, "0003_identity_auth")
        cols_reup = {c["name"] for c in inspect(eng).get_columns("users")}
        assert "password_hash" in cols_reup
    finally:
        eng.dispose()
