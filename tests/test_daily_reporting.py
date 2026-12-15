"""
Milestone 2 Automated Tests: Daily Construction Progress Reporting, Resource/Interruption
Observations, Decimal Expense Capture, Admin Review/Return Workflow, and RBAC Isolation.
All tests execute exclusively against isolated temporary SQLite databases.
"""
import os
from datetime import date, datetime, timedelta
from zoneinfo import ZoneInfo

import pytest
from alembic import command
from fastapi.testclient import TestClient
from sqlalchemy import inspect

import backend.database as db_module
from backend.bootstrap_admin import bootstrap_initial_admin
from backend.config import get_csrf_cookie_name
from backend.db_migrations import adopt_and_upgrade, build_alembic_config
from backend.main import app
from backend.models_db import AuditEvent, Organization, Project, User
from backend.services.auth_service import hash_password
from backend.services.daily_report_service import get_project_local_today


def _login(client: TestClient, email: str, password: str):
    res = client.post("/api/auth/login", json={"email": email, "password": password})
    if res.status_code == 200:
        csrf = client.cookies.get(get_csrf_cookie_name())
        if csrf:
            client.headers["X-CSRF-Token"] = csrf
    return res


@pytest.fixture()
def m2_env(tmp_path):
    """Isolated SQLite database with Alembic 0005 schema, 2 orgs, projects, activities, and PM assignments."""
    db_file = tmp_path / "m2_daily_reporting.db"
    iso_url = f"sqlite:///{db_file.resolve().as_posix()}"

    prev_db_url = os.environ.get("DATABASE_URL")
    prev_secret = os.environ.get("JWT_SECRET_KEY")
    os.environ["DATABASE_URL"] = iso_url
    os.environ["JWT_SECRET_KEY"] = "isolated-m2-pytest-jwt-secret-key-at-least-32bytes"
    db_module.configure_database(iso_url)

    try:
        adopt_and_upgrade(iso_url)
        db = db_module.get_db_session()
        try:
            org1, admin1 = bootstrap_initial_admin(
                db,
                email="admin1@m2.local",
                password="Admin1StrongPassword!",
                full_name="Org1 Admin",
                org_name="Org1 Site Builders",
            )
            pm1 = User(
                organization_id=org1.id,
                full_name="Assigned Site PM",
                email="pm1@m2.local",
                password_hash=hash_password("Pm1StrongPassword!"),
                role="PROJECT_MANAGER",
                is_active=True,
            )
            pm2 = User(
                organization_id=org1.id,
                full_name="Other Org1 PM",
                email="pm2@m2.local",
                password_hash=hash_password("Pm2StrongPassword!"),
                role="PROJECT_MANAGER",
                is_active=True,
            )
            org2 = Organization(name="Org2 Constructors", slug="org2-constructors")
            db.add(org2)
            db.flush()

            admin2 = User(
                organization_id=org2.id,
                full_name="Org2 Admin",
                email="admin2@m2.local",
                password_hash=hash_password("Admin2StrongPassword!"),
                role="ADMIN",
                is_active=True,
            )
            pm_org2 = User(
                organization_id=org2.id,
                full_name="Org2 PM",
                email="pm_org2@m2.local",
                password_hash=hash_password("Org2PmPassword!"),
                role="PROJECT_MANAGER",
                is_active=True,
            )
            db.add_all([pm1, pm2, admin2, pm_org2])
            db.commit()
            ctx = {
                "admin1_id": admin1.id,
                "pm1_id": pm1.id,
                "pm2_id": pm2.id,
                "admin2_id": admin2.id,
                "pm_org2_id": pm_org2.id,
            }
        finally:
            db.close()

        with TestClient(app) as client:
            assert _login(client, "admin1@m2.local", "Admin1StrongPassword!").status_code == 200
            today = date.today()
            start_dt = (today - timedelta(days=30)).isoformat()
            end_dt = (today + timedelta(days=150)).isoformat()

            p1 = client.post(
                "/api/projects/setup",
                json={
                    "name": "Highway Corridor Pkg-1",
                    "project_code": "HWY-01",
                    "project_type": "Infrastructure",
                    "location": "Pune",
                    "currency_code": "INR",
                    "timezone": "Asia/Kolkata",
                    "approved_budget_amount": 50000000,
                    "planned_start": start_dt,
                    "planned_completion": end_dt,
                    "lifecycle_status": "Active",
                    "project_manager_user_id": ctx["pm1_id"],
                    "activities": [
                        {
                            "activity_code": "ACT-EXC",
                            "name": "Excavation",
                            "block_zone": "Zone A",
                            "floor_label": "Subgrade",
                            "planned_total_quantity": 500,
                            "unit_code": "m3",
                            "budget_amount": 1000000,
                            "baseline_start": start_dt,
                            "baseline_finish": end_dt,
                        },
                        {
                            "activity_code": "ACT-CON",
                            "name": "Concrete Lining",
                            "block_zone": "Zone A",
                            "floor_label": "Subgrade",
                            "planned_total_quantity": 250,
                            "unit_code": "m2",
                            "budget_amount": 2000000,
                            "baseline_start": start_dt,
                            "baseline_finish": end_dt,
                        },
                    ],
                },
            ).json()["project"]

            p_other = client.post(
                "/api/projects/setup",
                json={
                    "name": "Bridge Pkg-2",
                    "project_code": "BRG-02",
                    "project_type": "Infrastructure",
                    "location": "Nagpur",
                    "currency_code": "USD",
                    "timezone": "Asia/Kolkata",
                    "approved_budget_amount": 2000000,
                    "planned_start": start_dt,
                    "planned_completion": end_dt,
                    "lifecycle_status": "Active",
                    "project_manager_user_id": ctx["pm2_id"],
                    "activities": [
                        {
                            "activity_code": "ACT-BRG",
                            "name": "Piling",
                            "planned_total_quantity": 40,
                            "unit_code": "numbers",
                            "baseline_start": start_dt,
                            "baseline_finish": end_dt,
                        }
                    ],
                },
            ).json()["project"]

            acts_p1 = client.get(f"/api/projects/{p1['id']}/activities").json()["activities"]
            acts_other = client.get(f"/api/projects/{p_other['id']}/activities").json()["activities"]

            ctx.update({
                "p1_id": p1["id"],
                "p_other_id": p_other["id"],
                "p1_start": start_dt,
                "act1_id": acts_p1[0]["id"],
                "act2_id": acts_p1[1]["id"],
                "other_act_id": acts_other[0]["id"],
                "today": today.isoformat(),
                "yesterday": (today - timedelta(days=1)).isoformat(),
                "tomorrow": (today + timedelta(days=2)).isoformat(),
            })
            yield ctx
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


# 1, 8, 17, 19, 20, 22, 24, 25, 26, 27, 28, 29: Full Draft -> Edit -> Submit -> Return -> Resubmit -> Review + Audit
def test_daily_report_end_to_end_lifecycle_and_audit(m2_env):
    ctx = m2_env
    with TestClient(app) as pm1, TestClient(app) as admin1:
        assert _login(pm1, "pm1@m2.local", "Pm1StrongPassword!").status_code == 200
        assert _login(admin1, "admin1@m2.local", "Admin1StrongPassword!").status_code == 200

        # 1. Create Draft with multiple activities, workforce, equipment, materials, multiple delays, and Decimal expenses
        create_res = pm1.post(
            "/api/daily-reports",
            json={
                "project_id": ctx["p1_id"],
                "report_date": ctx["yesterday"],
                "weather_condition": "Clear",
                "rainfall_mm": 0,
                "weather_stoppage_hours": 0,
                "general_remarks": "Smooth morning excavation shift",
                "activity_progress": [
                    {"activity_id": ctx["act1_id"], "completed_quantity_today": 25.5, "work_hours": 6.5, "remarks": "North pit"},
                    {"activity_id": ctx["act2_id"], "completed_quantity_today": 18.0, "work_hours": 5.0},
                ],
                "workforce_observation": {
                    "workers_present": 35,
                    "skilled_workers_present": 15,
                    "unskilled_workers_present": 20,
                    "actual_work_hours": 8.0,
                    "overtime_hours": 1.5,
                },
                "equipment_observations": [
                    {"equipment_type": "Excavator", "required_count": 2, "available_count": 2, "operating_hours": 7.5, "downtime_hours": 0.5, "breakdown_count": 0}
                ],
                "material_observations": [
                    {"material_name": "OPC Cement", "quantity_received": 100, "quantity_consumed": 45, "closing_stock": 155, "unit_code": "bags", "availability_status": "SUFFICIENT"}
                ],
                "delay_events": [
                    {"activity_id": ctx["act1_id"], "category": "EQUIPMENT_BREAKDOWN", "description": "Hydraulic hose replacement", "duration_hours": 0.5, "resolved": True},
                    {"category": "SITE_ACCESS", "description": "Gate delivery queue", "duration_hours": 0.75, "resolved": True},
                ],
                "expense_entries": [
                    {"expense_category": "LABOUR", "description": "Daily crew wages", "amount": "12500.45", "activity_id": ctx["act1_id"], "vendor_name": "Site Payroll"},
                    {"expense_category": "MATERIALS", "description": "Binding wire", "amount": "2499.55"},
                    {"expense_category": "TRANSPORTATION", "description": "Tipper diesel", "amount": "1000.10"},
                ],
            },
        )
        assert create_res.status_code == 201, create_res.text
        draft = create_res.json()
        assert draft["status"] == "DRAFT"
        assert draft["version"] == 1
        assert len(draft["activity_progress"]) == 2
        assert draft["activity_progress"][0]["unit_code_snapshot"] == "m3"
        assert draft["activity_progress"][1]["unit_code_snapshot"] == "m2"
        assert len(draft["delay_events"]) == 2
        assert len(draft["expense_entries"]) == 3
        # 20 & 22: Exact Decimal addition: 12500.45 + 2499.55 + 1000.10 = 16000.10
        assert draft["daily_expense_total_decimal"] == "16000.10"
        assert draft["daily_expense_total"] == 16000.1

        report_id = draft["id"]

        # 24. Edit draft & check optimistic concurrency lock
        stale_res = pm1.put(
            f"/api/daily-reports/{report_id}",
            json={"expected_version": 99, "general_remarks": "Stale edit"},
        )
        assert stale_res.status_code == 409

        edit_res = pm1.put(
            f"/api/daily-reports/{report_id}",
            json={
                "expected_version": draft["version"],
                "general_remarks": "Updated draft remarks",
                "activity_progress": [
                    {"activity_id": ctx["act1_id"], "completed_quantity_today": 30.0},
                ],
                "expense_entries": [
                    {"expense_category": "LABOUR", "description": "Crew wages adjusted", "amount": "15000.25"},
                ],
            },
        )
        assert edit_res.status_code == 200
        assert edit_res.json()["version"] == 2
        assert edit_res.json()["daily_expense_total_decimal"] == "15000.25"

        # Submit report
        sub_res = pm1.post(f"/api/daily-reports/{report_id}/submit")
        assert sub_res.status_code == 200
        assert sub_res.json()["status"] == "SUBMITTED"

        # 25. Submitted report cannot be edited by PM
        locked_edit = pm1.put(
            f"/api/daily-reports/{report_id}",
            json={"general_remarks": "Trying to edit submitted"},
        )
        assert locked_edit.status_code == 409

        # 3. Admin lists organization reports with filters and opens report
        admin_list = admin1.get(f"/api/admin/daily-reports?project_id={ctx['p1_id']}&status=SUBMITTED")
        assert admin_list.status_code == 200
        assert len(admin_list.json()) == 1
        assert admin1.get(f"/api/admin/daily-reports/{report_id}").status_code == 200

        # 27. Admin returns report with required review_note (empty note rejected)
        bad_ret = admin1.post(f"/api/admin/daily-reports/{report_id}/return", json={"review_note": ""})
        assert bad_ret.status_code == 422

        ret_res = admin1.post(
            f"/api/admin/daily-reports/{report_id}/return",
            json={"review_note": "Please attach tipper fuel voucher expense row."},
        )
        assert ret_res.status_code == 200
        assert ret_res.json()["status"] == "RETURNED"
        assert "fuel voucher" in ret_res.json()["review_note"]

        # 28. PM edits RETURNED report and resubmits
        pm_reedit = pm1.put(
            f"/api/daily-reports/{report_id}",
            json={
                "activity_progress": [{"activity_id": ctx["act1_id"], "completed_quantity_today": 30.0}],
                "expense_entries": [
                    {"expense_category": "LABOUR", "description": "Crew wages adjusted", "amount": "15000.25"},
                    {"expense_category": "TRANSPORTATION", "description": "Tipper fuel voucher #88", "amount": "999.75", "reference_number": "INV-88"},
                ],
            },
        )
        assert pm_reedit.status_code == 200
        assert pm_reedit.json()["daily_expense_total_decimal"] == "16000.00"

        resub = pm1.post(f"/api/daily-reports/{report_id}/submit")
        assert resub.status_code == 200
        assert resub.json()["status"] == "SUBMITTED"

        # 26. Admin reviews resubmitted report
        rev_res = admin1.post(
            f"/api/admin/daily-reports/{report_id}/review",
            json={"review_note": "Verified and accepted."},
        )
        assert rev_res.status_code == 200
        assert rev_res.json()["status"] == "REVIEWED"

        # Reviewed report stays locked against PM edits
        assert pm1.put(f"/api/daily-reports/{report_id}", json={"general_remarks": "Reopen"}).status_code == 409

    # 29. Verify full audit trail
    db = db_module.get_db_session()
    try:
        actions = [
            e.action
            for e in db.query(AuditEvent)
            .filter(AuditEvent.entity_type == "daily_report", AuditEvent.entity_id == str(report_id))
            .order_by(AuditEvent.id.asc())
            .all()
        ]
        for expected in (
            "DAILY_REPORT_CREATED",
            "DAILY_REPORT_UPDATED",
            "DAILY_REPORT_SUBMITTED",
            "DAILY_REPORT_RETURNED",
            "DAILY_REPORT_RESUBMITTED",
            "DAILY_REPORT_REVIEWED",
        ):
            assert expected in actions, f"Missing audit action {expected} in {actions}"
    finally:
        db.close()


# 2, 4, 5, 6, 7: Authorization, cross-org isolation, duplicate report, and date/timezone bounds
def test_daily_report_security_duplicates_and_date_bounds(m2_env):
    ctx = m2_env
    with TestClient(app) as pm1, TestClient(app) as pm2, TestClient(app) as admin2, TestClient(app) as admin1:
        assert _login(pm1, "pm1@m2.local", "Pm1StrongPassword!").status_code == 200
        assert _login(pm2, "pm2@m2.local", "Pm2StrongPassword!").status_code == 200
        assert _login(admin2, "admin2@m2.local", "Admin2StrongPassword!").status_code == 200
        assert _login(admin1, "admin1@m2.local", "Admin1StrongPassword!").status_code == 200

        # Admin cannot impersonate PM to submit a daily report
        assert admin1.post(
            "/api/daily-reports",
            json={"project_id": ctx["p1_id"], "report_date": ctx["today"], "no_work_performed": True, "no_work_reason": "Holiday"},
        ).status_code == 403

        # 2. PM1 cannot create report for unassigned p_other
        assert pm1.post(
            "/api/daily-reports",
            json={"project_id": ctx["p_other_id"], "report_date": ctx["today"], "no_work_performed": True, "no_work_reason": "Holiday"},
        ).status_code == 403

        # 6. Future date rejected (plus DST timezone check)
        future_res = pm1.post(
            "/api/daily-reports",
            json={"project_id": ctx["p1_id"], "report_date": ctx["tomorrow"], "no_work_performed": True, "no_work_reason": "Planned off"},
        )
        assert future_res.status_code == 422

        # DST boundary verification: 2026-03-08 06:30 UTC is 2026-03-08 02:30 EDT in America/New_York vs 01:30 in Chicago
        ny_proj = Project(
            name="TZ Check", location="NY", project_manager="PM", planned_start="2026-01-01",
            planned_completion="2026-12-31", timezone="America/New_York",
        )
        utc_ref = datetime(2026, 3, 8, 4, 30, tzinfo=ZoneInfo("UTC"))  # 23:30 EST on Mar 7 in New York!
        assert get_project_local_today(ny_proj, utc_ref) == date(2026, 3, 7)

        # 7. Date before project start rejected
        pre_start = (date.fromisoformat(ctx["p1_start"]) - timedelta(days=5)).isoformat()
        early_res = pm1.post(
            "/api/daily-reports",
            json={"project_id": ctx["p1_id"], "report_date": pre_start, "no_work_performed": True, "no_work_reason": "Pre-start"},
        )
        assert early_res.status_code == 422

        # Create valid report on today
        ok = pm1.post(
            "/api/daily-reports",
            json={
                "project_id": ctx["p1_id"],
                "report_date": ctx["today"],
                "no_work_performed": True,
                "no_work_reason": "Public holiday declared on site",
            },
        )
        assert ok.status_code == 201
        rep_id = ok.json()["id"]

        # 5. Duplicate report for same project/date rejected with 409
        dup = pm1.post(
            "/api/daily-reports",
            json={
                "project_id": ctx["p1_id"],
                "report_date": ctx["today"],
                "no_work_performed": True,
                "no_work_reason": "Duplicate day",
            },
        )
        assert dup.status_code == 409

        # 4. Cross-org Admin2 and unassigned Org1 PM2 cannot read or review/return Org1's report
        assert pm2.get(f"/api/daily-reports/{rep_id}").status_code == 403
        assert admin2.get(f"/api/admin/daily-reports/{rep_id}").status_code == 403
        assert admin2.post(f"/api/admin/daily-reports/{rep_id}/review", json={}).status_code == 403
        assert admin2.post(f"/api/admin/daily-reports/{rep_id}/return", json={"review_note": "Cross org"}).status_code == 403


# 9, 10, 11, 12, 13, 14, 15, 16, 18, 21, 23: Comprehensive field & nested relation validations
def test_daily_report_field_and_child_validations(m2_env):
    ctx = m2_env
    with TestClient(app) as pm1:
        assert _login(pm1, "pm1@m2.local", "Pm1StrongPassword!").status_code == 200

        base = {"project_id": ctx["p1_id"], "report_date": ctx["yesterday"]}

        # 12. No-work without reason rejected
        assert pm1.post("/api/daily-reports", json={**base, "no_work_performed": True}).status_code == 422

        # 9. Cross-project activity rejected
        assert pm1.post(
            "/api/daily-reports",
            json={**base, "activity_progress": [{"activity_id": ctx["other_act_id"], "completed_quantity_today": 5}]},
        ).status_code == 422

        # 10. Negative progress quantity rejected
        assert pm1.post(
            "/api/daily-reports",
            json={**base, "activity_progress": [{"activity_id": ctx["act1_id"], "completed_quantity_today": -1}]},
        ).status_code == 422

        # 11. Unit mismatch on activity rejected
        assert pm1.post(
            "/api/daily-reports",
            json={**base, "activity_progress": [{"activity_id": ctx["act1_id"], "completed_quantity_today": 5, "unit_code": "tonnes"}]},
        ).status_code == 422

        # 13. Workforce skilled + unskilled exceeding workers_present rejected
        assert pm1.post(
            "/api/daily-reports",
            json={
                **base,
                "no_work_performed": True,
                "no_work_reason": "Rain",
                "workforce_observation": {"workers_present": 10, "skilled_workers_present": 7, "unskilled_workers_present": 6},
            },
        ).status_code == 422

        # 14 & 15. Equipment available > required rejected; operating + downtime > 24 rejected
        assert pm1.post(
            "/api/daily-reports",
            json={
                **base,
                "no_work_performed": True,
                "no_work_reason": "Inspection",
                "equipment_observations": [{"equipment_type": "Crane", "required_count": 1, "available_count": 2}],
            },
        ).status_code == 422
        assert pm1.post(
            "/api/daily-reports",
            json={
                **base,
                "no_work_performed": True,
                "no_work_reason": "Inspection",
                "equipment_observations": [{"equipment_type": "Crane", "available_count": 1, "operating_hours": 16, "downtime_hours": 10}],
            },
        ).status_code == 422

        # 16. Material invalid unit / negative quantity rejected
        assert pm1.post(
            "/api/daily-reports",
            json={
                **base,
                "no_work_performed": True,
                "no_work_reason": "Material audit",
                "material_observations": [{"material_name": "Cement", "quantity_received": 10, "quantity_consumed": 5, "unit_code": "gallons"}],
            },
        ).status_code == 422

        # 18. Delay event invalid duration / end_time <= start_time rejected
        assert pm1.post(
            "/api/daily-reports",
            json={
                **base,
                "no_work_performed": True,
                "no_work_reason": "Weather stop",
                "delay_events": [{"category": "WEATHER", "description": "Heavy rain", "duration_hours": 0}],
            },
        ).status_code == 422
        assert pm1.post(
            "/api/daily-reports",
            json={
                **base,
                "no_work_performed": True,
                "no_work_reason": "Weather stop",
                "delay_events": [{"category": "WEATHER", "description": "Rain", "duration_hours": 2, "start_time": "14:00:00", "end_time": "12:00:00"}],
            },
        ).status_code == 422

        # 21 & 23. Wrong expense currency rejected; cross-project expense activity rejected
        assert pm1.post(
            "/api/daily-reports",
            json={
                **base,
                "no_work_performed": True,
                "no_work_reason": "Admin day",
                "expense_entries": [{"expense_category": "LABOUR", "description": "Wages", "amount": "500.00", "currency_code": "USD"}],
            },
        ).status_code == 422
        assert pm1.post(
            "/api/daily-reports",
            json={
                **base,
                "no_work_performed": True,
                "no_work_reason": "Admin day",
                "expense_entries": [{"expense_category": "LABOUR", "description": "Wages", "amount": "500.00", "activity_id": ctx["other_act_id"]}],
            },
        ).status_code == 422


# 30. Alembic 0005 downgrade & re-upgrade safety on isolated DB
def test_alembic_0005_downgrade_and_upgrade_isolated(tmp_path):
    db_file = tmp_path / "downgrade_0005.db"
    iso_url = f"sqlite:///{db_file.resolve().as_posix()}"
    cfg = build_alembic_config(iso_url)
    command.upgrade(cfg, "head")

    eng = db_module.create_configured_engine(iso_url)
    try:
        tables_up = set(inspect(eng).get_table_names())
        for tbl in (
            "daily_reports",
            "daily_activity_progress",
            "workforce_observations",
            "equipment_observations",
            "material_observations",
            "delay_events",
            "expense_entries",
        ):
            assert tbl in tables_up

        command.downgrade(cfg, "0004_admin_project_setup")
        tables_down = set(inspect(eng).get_table_names())
        assert "daily_reports" not in tables_down
        assert "expense_entries" not in tables_down

        command.upgrade(cfg, "head")
        tables_reup = set(inspect(eng).get_table_names())
        assert "daily_reports" in tables_reup
        assert "expense_entries" in tables_reup
    finally:
        eng.dispose()
