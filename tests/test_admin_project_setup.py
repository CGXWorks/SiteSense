"""
Milestone 1.3 Automated Tests: Admin Project Setup, Working Calendars, Baseline Versioning,
Activities, Finish-to-Start Dependencies, Budget Allocation, and RBAC Enforcement.
All tests run against isolated temporary SQLite databases and never modify `sitesense.db`.
"""
import os
from datetime import date

import pytest
from alembic import command
from fastapi.testclient import TestClient
from sqlalchemy import inspect

import backend.database as db_module
from backend.bootstrap_admin import bootstrap_initial_admin
from backend.config import get_csrf_cookie_name
from backend.db_migrations import adopt_and_upgrade, build_alembic_config
from backend.main import app
from backend.models_db import (
    Activity,
    ActivityBaselineVersion,
    ActivityDependency,
    Organization,
    Project,
    ProjectAssignment,
    ProjectBaseline,
    User,
    WorkingCalendar,
)
from backend.services.auth_service import hash_password
from backend.services.project_setup_service import count_working_days


def _login(client: TestClient, email: str, password: str):
    res = client.post("/api/auth/login", json={"email": email, "password": password})
    if res.status_code == 200:
        csrf = client.cookies.get(get_csrf_cookie_name())
        if csrf:
            client.headers["X-CSRF-Token"] = csrf
    return res


@pytest.fixture()
def setup_env(tmp_path):
    """Isolated SQLite database with Alembic head schema, two organizations, Admins, and PMs."""
    db_file = tmp_path / "m1_3_project_setup.db"
    iso_url = f"sqlite:///{db_file.resolve().as_posix()}"

    prev_db_url = os.environ.get("DATABASE_URL")
    prev_secret = os.environ.get("JWT_SECRET_KEY")
    os.environ["DATABASE_URL"] = iso_url
    os.environ["JWT_SECRET_KEY"] = "isolated-m1-3-pytest-jwt-secret-key-32chars"
    db_module.configure_database(iso_url)

    try:
        adopt_and_upgrade(iso_url)
        db = db_module.get_db_session()
        try:
            org1, admin1 = bootstrap_initial_admin(
                db,
                email="admin1@m13test.local",
                password="Admin1Password123!",
                full_name="M13 Org1 Admin",
                org_name="Org One Builders",
            )
            pm1 = User(
                organization_id=org1.id,
                full_name="Active PM One",
                email="pm1@m13test.local",
                password_hash=hash_password("Pm1Password123!"),
                role="PROJECT_MANAGER",
                is_active=True,
            )
            pm_inactive = User(
                organization_id=org1.id,
                full_name="Inactive PM",
                email="pm_inactive@m13test.local",
                password_hash=hash_password("InactivePm123!"),
                role="PROJECT_MANAGER",
                is_active=False,
            )
            org2 = Organization(name="Org Two Builders", slug="org-two-builders")
            db.add(org2)
            db.flush()

            admin2 = User(
                organization_id=org2.id,
                full_name="M13 Org2 Admin",
                email="admin2@m13test.local",
                password_hash=hash_password("Admin2Password123!"),
                role="ADMIN",
                is_active=True,
            )
            pm_org2 = User(
                organization_id=org2.id,
                full_name="Org2 PM",
                email="pm_org2@m13test.local",
                password_hash=hash_password("Org2PmPassword123!"),
                role="PROJECT_MANAGER",
                is_active=True,
            )
            db.add_all([pm1, pm_inactive, admin2, pm_org2])
            db.commit()

            ctx = {
                "org1_id": org1.id,
                "org2_id": org2.id,
                "admin1_id": admin1.id,
                "admin2_id": admin2.id,
                "pm1_id": pm1.id,
                "pm_inactive_id": pm_inactive.id,
                "pm_org2_id": pm_org2.id,
            }
        finally:
            db.close()

        with TestClient(app) as client:
            yield ctx, client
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


def _sample_setup_payload(ctx, **overrides):
    base = {
        "name": "Residential Building A",
        "project_code": "RBA-2026",
        "project_type": "Residential",
        "location": "Pune, Maharashtra",
        "site_address": "Plot 12, Baner Road",
        "reference_number": "TND-9001",
        "description": "G+6 Residential Tower",
        "currency_code": "INR",
        "timezone": "Asia/Kolkata",
        "approved_budget_amount": 10000000.0,
        "planned_start": "2026-01-01",
        "planned_completion": "2026-06-30",
        "lifecycle_status": "Active",
        "project_manager_user_id": ctx["pm1_id"],
        "activities": [
            {
                "client_key": "ACT-001",
                "activity_code": "ACT-001",
                "name": "Excavation",
                "block_zone": "Block A",
                "floor_label": "Ground",
                "zone_label": "North",
                "planned_total_quantity": 500,
                "unit_code": "m3",
                "budget_amount": 1500000,
                "baseline_start": "2026-01-02",
                "baseline_finish": "2026-01-20",
            },
            {
                "client_key": "ACT-002",
                "activity_code": "ACT-002",
                "name": "Foundation concrete",
                "block_zone": "Block A",
                "floor_label": "Ground",
                "zone_label": "North",
                "planned_total_quantity": 100,
                "unit_code": "m3",
                "budget_amount": 2500000,
                "baseline_start": "2026-01-21",
                "baseline_finish": "2026-02-15",
            },
            {
                "client_key": "ACT-003",
                "activity_code": "ACT-003",
                "name": "Brickwork",
                "block_zone": "Block B",
                "floor_label": "First",
                "zone_label": "South",
                "planned_total_quantity": 250,
                "unit_code": "m2",
                "budget_amount": 1000000,
                "baseline_start": "2026-02-16",
                "baseline_finish": "2026-03-20",
            },
        ],
        "dependencies": [
            {"predecessor_key": "ACT-001", "successor_key": "ACT-002"},
            {"predecessor_key": "ACT-002", "successor_key": "ACT-003"},
        ],
    }
    base.update(overrides)
    return base


# 1, 7, 9, 10, 11, 12, 17, 18: Atomic project setup, baseline v1, multiple blocks/floors/units, budget summary & PM assignment
def test_admin_atomic_project_setup_baseline_activities_dependencies(setup_env):
    ctx, _ = setup_env
    with TestClient(app) as admin_client:
        assert _login(admin_client, "admin1@m13test.local", "Admin1Password123!").status_code == 200

        payload = _sample_setup_payload(ctx)
        res = admin_client.post("/api/projects/setup", json=payload)
        assert res.status_code == 201, res.text
        data = res.json()

        proj = data["project"]
        assert proj["project_code"] == "RBA-2026"
        assert proj["currency_code"] == "INR"
        assert proj["approved_budget_amount"] == 10000000.0
        assert proj["has_genuine_risk"] is False
        assert proj["assigned_pm_names"] == ["Active PM One"]

        baseline = data["current_baseline"]
        assert baseline["version"] == 1
        assert baseline["is_current"] is True
        assert baseline["approval_status"] == "APPROVED"
        assert baseline["approved_by"] == ctx["admin1_id"]
        assert baseline["planned_working_days"] > 0

        budget = data["budget_summary"]
        assert budget["approved_budget"] == 10000000.0
        assert budget["allocated_budget"] == 5000000.0
        assert budget["unallocated_budget"] == 5000000.0
        assert budget["exceeds_budget"] is False

        # Verify schedule overview exposes all blocks/floors, dependencies, and working calendar
        sched = admin_client.get(f"/api/projects/{proj['id']}/schedule")
        assert sched.status_code == 200
        sdata = sched.json()
        assert len(sdata["activities"]) == 3
        blocks_floors = {(a["block_zone"], a["floor_label"], a["unit_code"]) for a in sdata["activities"]}
        assert ("Block A", "Ground", "m3") in blocks_floors
        assert ("Block B", "First", "m2") in blocks_floors
        assert len(sdata["dependencies"]) == 2
        assert sdata["working_calendar"] is not None


# 2, 3, 4, 5, 11, 17, 19, 20: Project creation validation & rollback atomicity
def test_project_setup_validation_and_rollback(setup_env):
    ctx, _ = setup_env
    with TestClient(app) as admin1, TestClient(app) as admin2:
        assert _login(admin1, "admin1@m13test.local", "Admin1Password123!").status_code == 200
        assert _login(admin2, "admin2@m13test.local", "Admin2Password123!").status_code == 200

        # Valid project in Org1
        ok = admin1.post("/api/projects/setup", json=_sample_setup_payload(ctx))
        assert ok.status_code == 201

        # 2. Duplicate project code inside Org1 rejected (409), while Org2 can reuse same code
        dup_org1 = admin1.post("/api/projects/setup", json=_sample_setup_payload(ctx, name="Duplicate Code Build"))
        assert dup_org1.status_code == 409

        org2_ok = admin2.post(
            "/api/projects/setup",
            json=_sample_setup_payload(ctx, project_manager_user_id=ctx["pm_org2_id"]),
        )
        assert org2_ok.status_code == 201

        # 3. Negative budget rejected
        neg_budget = admin1.post(
            "/api/projects/setup",
            json=_sample_setup_payload(ctx, project_code="NEG-1", approved_budget_amount=-100),
        )
        assert neg_budget.status_code == 422

        # 4. Invalid currency rejected
        bad_curr = admin1.post(
            "/api/projects/setup",
            json=_sample_setup_payload(ctx, project_code="BAD-CURR", currency_code="ZZZ"),
        )
        assert bad_curr.status_code == 422

        # 5. Invalid project dates (completion <= start) rejected
        bad_dates = admin1.post(
            "/api/projects/setup",
            json=_sample_setup_payload(
                ctx, project_code="BAD-DT", planned_start="2026-06-01", planned_completion="2026-05-01"
            ),
        )
        assert bad_dates.status_code == 422

        # 11. Invalid physical unit rejected & transaction rolled back cleanly
        bad_unit = admin1.post(
            "/api/projects/setup",
            json=_sample_setup_payload(
                ctx,
                project_code="BAD-UNIT",
                activities=[
                    {
                        "activity_code": "A1",
                        "name": "Bad Unit Work",
                        "planned_total_quantity": 10,
                        "unit_code": "gallons",
                        "baseline_start": "2026-01-05",
                        "baseline_finish": "2026-01-10",
                    }
                ],
                dependencies=[],
            ),
        )
        assert bad_unit.status_code == 422

        # 17. Activity budget exceeding approved project budget rejected & rolled back
        over_budget = admin1.post(
            "/api/projects/setup",
            json=_sample_setup_payload(
                ctx,
                project_code="OVER-BUDGET",
                approved_budget_amount=100000,
                activities=[
                    {
                        "activity_code": "A1",
                        "name": "Too Expensive",
                        "planned_total_quantity": 10,
                        "unit_code": "units",
                        "budget_amount": 150000,
                        "baseline_start": "2026-01-05",
                        "baseline_finish": "2026-01-10",
                    }
                ],
                dependencies=[],
            ),
        )
        assert over_budget.status_code == 422

        # 19 & 20. Inactive PM rejected; Cross-org PM rejected; Active without PM rejected
        inact_pm = admin1.post(
            "/api/projects/setup",
            json=_sample_setup_payload(ctx, project_code="INACT-PM", project_manager_user_id=ctx["pm_inactive_id"]),
        )
        assert inact_pm.status_code == 422

        cross_org_pm = admin1.post(
            "/api/projects/setup",
            json=_sample_setup_payload(ctx, project_code="CROSS-PM", project_manager_user_id=ctx["pm_org2_id"]),
        )
        assert cross_org_pm.status_code == 403

        active_no_pm = admin1.post(
            "/api/projects/setup",
            json=_sample_setup_payload(ctx, project_code="ACT-NOPM", project_manager_user_id=None, lifecycle_status="Active"),
        )
        assert active_no_pm.status_code == 422

        # Verify none of those rolled-back codes exist in DB
        all_codes = {p["project_code"] for p in admin1.get("/api/projects").json()}
        assert all_codes == {"RBA-2026"}


# 6. Working Calendar CRUD, validation, and working-day calculation
def test_working_calendar_crud_validation_and_working_days(setup_env):
    _, _ = setup_env
    with TestClient(app) as admin1:
        assert _login(admin1, "admin1@m13test.local", "Admin1Password123!").status_code == 200

        # Auto-creates configurable default calendar for Org1
        cals = admin1.get("/api/calendars")
        assert cals.status_code == 200
        assert len(cals.json()) == 1
        assert cals.json()[0]["workdays_per_week"] == 6

        # Invalid weekday rejected & duplicate holiday rejected
        bad_day = admin1.post(
            "/api/calendars",
            json={"name": "Bad Day", "timezone": "Asia/Kolkata", "working_weekdays": [0, 8], "work_hours_per_day": 8},
        )
        assert bad_day.status_code == 422

        dup_hol = admin1.post(
            "/api/calendars",
            json={
                "name": "Dup Holiday",
                "timezone": "Asia/Kolkata",
                "working_weekdays": [0, 1, 2, 3, 4],
                "work_hours_per_day": 8,
                "holidays": ["2026-01-26", "2026-01-26"],
            },
        )
        assert dup_hol.status_code == 422

        # Valid 5-day calendar with holiday: Mon Jan 5..Sun Jan 11 2026 minus holiday Jan 7 = 4 working days
        created = admin1.post(
            "/api/calendars",
            json={
                "name": "5-Day Corporate",
                "timezone": "Asia/Kolkata",
                "working_weekdays": [0, 1, 2, 3, 4],
                "work_hours_per_day": 8.5,
                "holidays": ["2026-01-07"],
                "is_default": False,
            },
        )
        assert created.status_code == 201
        cal_id = created.json()["id"]

        db = db_module.get_db_session()
        try:
            cal_obj = db.query(WorkingCalendar).filter(WorkingCalendar.id == cal_id).first()
            assert count_working_days(cal_obj, date(2026, 1, 5), date(2026, 1, 11)) == 4
        finally:
            db.close()


# 8. Baseline revision versioning & immutable history & prediction provenance
def test_baseline_revision_history_and_prediction_link(setup_env):
    ctx, _ = setup_env
    with TestClient(app) as admin1:
        assert _login(admin1, "admin1@m13test.local", "Admin1Password123!").status_code == 200

        setup_res = admin1.post("/api/projects/setup", json=_sample_setup_payload(ctx))
        assert setup_res.status_code == 201
        proj_id = setup_res.json()["project"]["id"]
        v1_id = setup_res.json()["current_baseline"]["id"]

        # Create baseline v2 revision
        rev = admin1.post(
            f"/api/projects/{proj_id}/baselines",
            json={
                "planned_start_date": "2026-01-01",
                "planned_completion_date": "2026-08-31",
                "budget_amount": 12000000.0,
                "currency_code": "INR",
                "reason": "Approved foundation scope expansion",
            },
        )
        assert rev.status_code == 201, rev.text
        v2 = rev.json()
        assert v2["version"] == 2
        assert v2["is_current"] is True
        assert v2["reason"] == "Approved foundation scope expansion"

        # History retains v1 untouched & marks v1 is_current=False
        hist = admin1.get(f"/api/projects/{proj_id}/baselines").json()
        assert [b["version"] for b in hist] == [2, 1]
        v1_row = [b for b in hist if b["version"] == 1][0]
        assert v1_row["id"] == v1_id
        assert v1_row["is_current"] is False
        assert v1_row["budget_amount"] == 10000000.0

        # Over-budget baseline revision (trying to shrink below allocated 5,000,000) is rejected
        bad_rev = admin1.post(
            f"/api/projects/{proj_id}/baselines",
            json={
                "planned_start_date": "2026-01-01",
                "planned_completion_date": "2026-08-31",
                "budget_amount": 4000000.0,
                "currency_code": "INR",
                "reason": "Invalid budget slash",
            },
        )
        assert bad_rev.status_code == 422

        # Run prediction and verify PredictionHistory records baseline v2 context
        pred = admin1.post("/api/predictions/predict", json={"project_id": proj_id})
        assert pred.status_code == 200
        db = db_module.get_db_session()
        try:
            from backend.models_db import PredictionHistory

            ph = db.query(PredictionHistory).filter(PredictionHistory.project_id == proj_id).first()
            assert ph is not None
            assert ph.project_baseline_id == v2["id"]
        finally:
            db.close()


# 12, 13, 14, 15, 16, 17: Activity CRUD + FS dependency cycle/self/cross-project/duplicate/budget checks
def test_activity_and_dependency_constraints(setup_env):
    ctx, _ = setup_env
    with TestClient(app) as admin1:
        assert _login(admin1, "admin1@m13test.local", "Admin1Password123!").status_code == 200

        p1 = admin1.post(
            "/api/projects/setup",
            json=_sample_setup_payload(ctx, project_code="P-ONE", activities=[], dependencies=[]),
        ).json()["project"]
        p2 = admin1.post(
            "/api/projects/setup",
            json=_sample_setup_payload(ctx, project_code="P-TWO", activities=[], dependencies=[]),
        ).json()["project"]

        a1 = admin1.post(
            f"/api/projects/{p1['id']}/activities",
            json={
                "activity_code": "A1",
                "name": "Site Grading",
                "planned_total_quantity": 200,
                "unit_code": "m2",
                "budget_amount": 6000000,
                "baseline_start": "2026-01-05",
                "baseline_finish": "2026-01-20",
            },
        ).json()
        a2 = admin1.post(
            f"/api/projects/{p1['id']}/activities",
            json={
                "activity_code": "A2",
                "name": "Steel Erection",
                "planned_total_quantity": 40,
                "unit_code": "tonnes",
                "budget_amount": 3000000,
                "baseline_start": "2026-01-21",
                "baseline_finish": "2026-02-10",
            },
        ).json()
        a3 = admin1.post(
            f"/api/projects/{p1['id']}/activities",
            json={
                "activity_code": "A3",
                "name": "Cladding",
                "planned_total_quantity": 500,
                "unit_code": "numbers",
                "budget_amount": 1000000,
                "baseline_start": "2026-02-01",
                "baseline_finish": "2026-02-28",
            },
        ).json()
        a_other = admin1.post(
            f"/api/projects/{p2['id']}/activities",
            json={
                "activity_code": "B1",
                "name": "Other Project Act",
                "planned_total_quantity": 10,
                "unit_code": "lots",
                "baseline_start": "2026-01-05",
                "baseline_finish": "2026-01-15",
            },
        ).json()

        # Exceeding remaining unallocated (currently 10M allocated of 10M) fails with 422
        over = admin1.post(
            f"/api/projects/{p1['id']}/activities",
            json={
                "activity_code": "A4",
                "name": "Extra",
                "planned_total_quantity": 10,
                "unit_code": "units",
                "budget_amount": 1,
                "baseline_start": "2026-02-01",
                "baseline_finish": "2026-02-10",
            },
        )
        assert over.status_code == 422

        # Create A1 -> A2 and A2 -> A3 (with date contradiction warning + override reason)
        d1 = admin1.post(
            f"/api/projects/{p1['id']}/dependencies",
            json={"predecessor_activity_id": a1["id"], "successor_activity_id": a2["id"]},
        )
        assert d1.status_code == 201
        assert d1.json()["date_warning"] is None

        d2 = admin1.post(
            f"/api/projects/{p1['id']}/dependencies",
            json={
                "predecessor_activity_id": a2["id"],
                "successor_activity_id": a3["id"],
                "override_reason": "Fast-tracked elevation start",
            },
        )
        assert d2.status_code == 201
        assert d2.json()["date_warning"] is not None
        assert d2.json()["override_reason"] == "Fast-tracked elevation start"

        # 16. Duplicate dependency rejected with 409
        dup = admin1.post(
            f"/api/projects/{p1['id']}/dependencies",
            json={"predecessor_activity_id": a1["id"], "successor_activity_id": a2["id"]},
        )
        assert dup.status_code == 409

        # 13. Self-dependency rejected
        self_dep = admin1.post(
            f"/api/projects/{p1['id']}/dependencies",
            json={"predecessor_activity_id": a1["id"], "successor_activity_id": a1["id"]},
        )
        assert self_dep.status_code == 422

        # 14. Circular dependency (A3 -> A1) rejected
        cyc = admin1.post(
            f"/api/projects/{p1['id']}/dependencies",
            json={"predecessor_activity_id": a3["id"], "successor_activity_id": a1["id"]},
        )
        assert cyc.status_code == 422

        # 15. Cross-project dependency rejected
        cross = admin1.post(
            f"/api/projects/{p1['id']}/dependencies",
            json={"predecessor_activity_id": a1["id"], "successor_activity_id": a_other["id"]},
        )
        assert cross.status_code == 422


# 21, 22, 23, 24: Project Manager RBAC protections across all M1.3 endpoints
def test_project_manager_cannot_mutate_setup_or_access_unassigned(setup_env):
    ctx, _ = setup_env
    with TestClient(app) as admin1, TestClient(app) as pm1:
        assert _login(admin1, "admin1@m13test.local", "Admin1Password123!").status_code == 200
        assigned_proj = admin1.post(
            "/api/projects/setup", json=_sample_setup_payload(ctx, project_code="PM-ASSIGNED")
        ).json()["project"]
        unassigned_proj = admin1.post(
            "/api/projects/setup",
            json=_sample_setup_payload(
                ctx, project_code="PM-UNASSIGNED", project_manager_user_id=None, lifecycle_status="Planning"
            ),
        ).json()["project"]

        assert _login(pm1, "pm1@m13test.local", "Pm1Password123!").status_code == 200

        # 21. PM cannot create projects or working calendars
        assert pm1.post("/api/projects/setup", json=_sample_setup_payload(ctx, project_code="PM-ROGUE")).status_code == 403
        assert pm1.post(
            "/api/calendars",
            json={"name": "Rogue Cal", "timezone": "Asia/Kolkata", "working_weekdays": [0, 1, 2, 3, 4], "work_hours_per_day": 8},
        ).status_code == 403

        # 22 & 23. PM cannot modify approved budget, lifecycle_status, baseline, activities, or dependencies
        assert pm1.put(f"/api/projects/{assigned_proj['id']}", json={"approved_budget_amount": 999999}).status_code == 403
        assert pm1.put(f"/api/projects/{assigned_proj['id']}", json={"lifecycle_status": "Completed"}).status_code == 403
        assert pm1.post(
            f"/api/projects/{assigned_proj['id']}/baselines",
            json={
                "planned_start_date": "2026-01-01",
                "planned_completion_date": "2026-09-01",
                "budget_amount": 5000000,
                "currency_code": "INR",
                "reason": "PM unauthorized edit",
            },
        ).status_code == 403
        assert pm1.post(
            f"/api/projects/{assigned_proj['id']}/activities",
            json={
                "activity_code": "PM-ACT",
                "name": "Unauthorized",
                "planned_total_quantity": 10,
                "unit_code": "m3",
                "baseline_start": "2026-01-05",
                "baseline_finish": "2026-01-10",
            },
        ).status_code == 403

        # PM can view schedule/baselines/activities/dependencies READ-ONLY for assigned project
        assert pm1.get(f"/api/projects/{assigned_proj['id']}/schedule").status_code == 200
        assert pm1.get(f"/api/projects/{assigned_proj['id']}/baselines").status_code == 200
        assert pm1.get(f"/api/projects/{assigned_proj['id']}/activities").status_code == 200
        assert pm1.get(f"/api/projects/{assigned_proj['id']}/dependencies").status_code == 200

        # 24. PM cannot view another project's schedule, baselines, activities, or dependencies
        assert pm1.get(f"/api/projects/{unassigned_proj['id']}/schedule").status_code == 403
        assert pm1.get(f"/api/projects/{unassigned_proj['id']}/baselines").status_code == 403
        assert pm1.get(f"/api/projects/{unassigned_proj['id']}/activities").status_code == 403
        assert pm1.get(f"/api/projects/{unassigned_proj['id']}/dependencies").status_code == 403


# Alembic 0004 downgrade & upgrade safety on isolated DB
def test_alembic_0004_downgrade_and_upgrade_isolated(tmp_path):
    db_file = tmp_path / "downgrade_0004.db"
    iso_url = f"sqlite:///{db_file.resolve().as_posix()}"
    cfg = build_alembic_config(iso_url)
    command.upgrade(cfg, "head")

    eng = db_module.create_configured_engine(iso_url)
    try:
        insp = inspect(eng)
        assert "description" in {c["name"] for c in insp.get_columns("projects")}
        assert "approval_status" in {c["name"] for c in insp.get_columns("project_baselines")}
        assert "zone_label" in {c["name"] for c in insp.get_columns("activities")}
        assert "override_reason" in {c["name"] for c in insp.get_columns("activity_dependencies")}
        assert "project_baseline_id" in {c["name"] for c in insp.get_columns("prediction_history")}

        command.downgrade(cfg, "0003_identity_auth")
        insp_down = inspect(eng)
        assert "description" not in {c["name"] for c in insp_down.get_columns("projects")}
        assert "approval_status" not in {c["name"] for c in insp_down.get_columns("project_baselines")}

        command.upgrade(cfg, "head")
        insp_reup = inspect(eng)
        assert "description" in {c["name"] for c in insp_reup.get_columns("projects")}
        assert "project_baseline_id" in {c["name"] for c in insp_reup.get_columns("prediction_history")}
    finally:
        eng.dispose()
