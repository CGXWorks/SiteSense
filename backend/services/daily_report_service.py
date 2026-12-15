"""
Milestone 2 Domain Service: Daily Construction Progress Reporting, Resource/Interruption
Observations, and Decimal Expense Capture.
All validation, timezone date boundary checks, state transitions, and Decimal totals live here.
"""
from datetime import date, datetime, time
from decimal import Decimal
from typing import Any, Dict, List, Optional
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError
from sqlalchemy.orm import Session

from backend.models_db import (
    Activity,
    DailyActivityProgress,
    DailyReport,
    DelayEvent,
    EquipmentObservation,
    ExpenseEntry,
    MaterialObservation,
    Project,
    ProjectAssignment,
    User,
    WorkforceObservation,
    utc_now,
)
from backend.services.audit_service import record_audit_event
from backend.services.project_setup_service import (
    DomainConflictError,
    DomainValidationError,
    parse_iso_date,
    to_decimal_2,
    to_decimal_4,
)

DAILY_REPORT_STATUSES = ("DRAFT", "SUBMITTED", "REVIEWED", "RETURNED")
EDITABLE_REPORT_STATUSES = ("DRAFT", "RETURNED")
WEATHER_CONDITIONS = ("Clear", "Cloudy", "Rain", "Extreme Heat", "High Wind", "Good", "Fair", "Poor", "Other")
MATERIAL_AVAILABILITY_STATUSES = ("SUFFICIENT", "LOW", "SHORTAGE")
DELAY_EVENT_CATEGORIES = (
    "WORKFORCE_SHORTAGE",
    "EQUIPMENT_BREAKDOWN",
    "MATERIAL_SHORTAGE",
    "WEATHER",
    "DESIGN_CHANGE",
    "APPROVAL_DELAY",
    "SITE_ACCESS",
    "REWORK",
    "OTHER",
)
EXPENSE_CATEGORIES = (
    "LABOUR",
    "MATERIALS",
    "EQUIPMENT",
    "SUBCONTRACTOR",
    "TRANSPORTATION",
    "OTHER",
)
SUPPORTED_MATERIAL_UNITS = (
    "m3",
    "m2",
    "m",
    "kg",
    "tonnes",
    "bags",
    "litres",
    "numbers",
    "units",
    "lots",
)


def get_project_local_today(project: Project, reference_utc: Optional[datetime] = None) -> date:
    """Resolve current calendar date in the project's configured IANA timezone (DST-aware)."""
    tz_name = (project.timezone or "Asia/Kolkata").strip()
    try:
        tz = ZoneInfo(tz_name)
    except ZoneInfoNotFoundError:
        tz = ZoneInfo("Asia/Kolkata")
    now_utc = reference_utc or datetime.now(ZoneInfo("UTC"))
    return now_utc.astimezone(tz).date()


def validate_report_date_for_project(project: Project, report_date: date) -> None:
    """Reject future reporting dates (in project timezone) and dates before project planned_start."""
    project_today = get_project_local_today(project)
    if report_date > project_today:
        raise DomainValidationError(
            f"Report date {report_date.isoformat()} cannot be in the future (project local date is {project_today.isoformat()} in {project.timezone})."
        )
    project_start = parse_iso_date(project.planned_start, "planned_start")
    if report_date < project_start:
        raise DomainValidationError(
            f"Report date {report_date.isoformat()} cannot precede the project's planned start date ({project_start.isoformat()})."
        )


def verify_pm_assigned_to_project(db: Session, project_id: int, user: User) -> Project:
    """Ensure active PM is actively assigned to a same-organization project."""
    project = db.query(Project).filter(Project.id == project_id).first()
    if project is None:
        raise LookupError(f"Project {project_id} not found.")
    if project.organization_id != user.organization_id:
        raise PermissionError("Access denied: project belongs to another organization.")
    if user.role != "PROJECT_MANAGER":
        raise PermissionError("Only an assigned Project Manager can create or edit daily reports.")

    assigned = (
        db.query(ProjectAssignment.id)
        .filter(
            ProjectAssignment.project_id == project.id,
            ProjectAssignment.user_id == user.id,
            ProjectAssignment.is_active.is_(True),
            ProjectAssignment.assignment_role == "PROJECT_MANAGER",
        )
        .first()
    )
    if assigned is None:
        raise PermissionError("Access denied: you are not actively assigned to this project.")
    return project


def _validate_and_build_children(
    db: Session,
    report: DailyReport,
    project: Project,
    payload: Dict[str, Any],
) -> None:
    """Validate and replace nested child observations inside the active transaction."""
    project_activities: Dict[int, Activity] = {
        a.id: a
        for a in db.query(Activity)
        .filter(Activity.project_id == project.id, Activity.is_active.is_(True))
        .all()
    }

    # 1. Activity Progress Entries
    report.activity_progress.clear()
    db.flush()
    seen_activity_ids = set()
    for idx, row in enumerate(payload.get("activity_progress") or []):
        act_id = int(row["activity_id"])
        if act_id in seen_activity_ids:
            raise DomainConflictError(f"Duplicate progress entry for activity ID {act_id} in the same report.")
        seen_activity_ids.add(act_id)

        act = project_activities.get(act_id)
        if act is None:
            raise DomainValidationError(
                f"Activity ID {act_id} does not exist or does not belong to project '{project.name}'."
            )

        provided_unit = row.get("unit_code") or row.get("unit_code_snapshot")
        if provided_unit is not None and provided_unit.strip().lower() != act.unit_code.lower():
            raise DomainValidationError(
                f"Unit mismatch for activity '{act.activity_code}': expected '{act.unit_code}', got '{provided_unit}'."
            )

        qty = to_decimal_4(row.get("completed_quantity_today", 0))
        if qty < Decimal("0"):
            raise DomainValidationError(f"Completed quantity for '{act.activity_code}' cannot be negative.")

        wh = row.get("work_hours")
        wh_dec = to_decimal_2(wh) if wh is not None else None
        if wh_dec is not None and (wh_dec < Decimal("0") or wh_dec > Decimal("24")):
            raise DomainValidationError(f"Activity work hours ({wh_dec}) must be between 0 and 24.")

        report.activity_progress.append(
            DailyActivityProgress(
                activity_id=act.id,
                completed_quantity_today=qty,
                unit_code_snapshot=act.unit_code,
                work_hours=wh_dec,
                remarks=(row.get("remarks") or None),
            )
        )

    # 2. Workforce Observation (single summary per report initially)
    wf_in = payload.get("workforce_observation")
    if report.workforce_observation is not None:
        db.delete(report.workforce_observation)
        report.workforce_observation = None
        db.flush()

    if wf_in is not None:
        workers = int(wf_in.get("workers_present", 0))
        skilled = wf_in.get("skilled_workers_present")
        unskilled = wf_in.get("unskilled_workers_present")
        if workers < 0:
            raise DomainValidationError("workers_present cannot be negative.")
        if skilled is not None and int(skilled) < 0:
            raise DomainValidationError("skilled_workers_present cannot be negative.")
        if unskilled is not None and int(unskilled) < 0:
            raise DomainValidationError("unskilled_workers_present cannot be negative.")
        subtype_sum = (int(skilled) if skilled is not None else 0) + (
            int(unskilled) if unskilled is not None else 0
        )
        if subtype_sum > workers:
            raise DomainValidationError(
                f"Skilled + unskilled workers ({subtype_sum}) cannot exceed total workers_present ({workers})."
            )

        actual_hrs = to_decimal_2(wf_in["actual_work_hours"]) if wf_in.get("actual_work_hours") is not None else None
        ot_hrs = to_decimal_2(wf_in["overtime_hours"]) if wf_in.get("overtime_hours") is not None else None
        if actual_hrs is not None and actual_hrs < Decimal("0"):
            raise DomainValidationError("actual_work_hours cannot be negative.")
        if ot_hrs is not None and ot_hrs < Decimal("0"):
            raise DomainValidationError("overtime_hours cannot be negative.")

        report.workforce_observation = WorkforceObservation(
            workers_present=workers,
            skilled_workers_present=int(skilled) if skilled is not None else None,
            unskilled_workers_present=int(unskilled) if unskilled is not None else None,
            actual_work_hours=actual_hrs,
            overtime_hours=ot_hrs,
            remarks=wf_in.get("remarks") or None,
        )

    # 3. Equipment Observations
    report.equipment_observations.clear()
    db.flush()
    for eq in payload.get("equipment_observations") or []:
        eq_type = (eq.get("equipment_type") or "").strip()
        if not eq_type:
            raise DomainValidationError("equipment_type is required.")
        req_count = eq.get("required_count")
        avail_count = int(eq.get("available_count", 0))
        breakdown_count = int(eq.get("breakdown_count", 0))
        if req_count is not None and int(req_count) < 0:
            raise DomainValidationError("required_count cannot be negative.")
        if avail_count < 0 or breakdown_count < 0:
            raise DomainValidationError("Equipment available_count and breakdown_count cannot be negative.")
        if req_count is not None and avail_count > int(req_count):
            raise DomainValidationError(
                f"Available count ({avail_count}) for '{eq_type}' cannot exceed required count ({req_count})."
            )

        op_hrs = to_decimal_2(eq["operating_hours"]) if eq.get("operating_hours") is not None else None
        dt_hrs = to_decimal_2(eq["downtime_hours"]) if eq.get("downtime_hours") is not None else None
        if op_hrs is not None and (op_hrs < Decimal("0") or op_hrs > Decimal("24")):
            raise DomainValidationError(f"Equipment '{eq_type}' operating_hours must be between 0 and 24.")
        if dt_hrs is not None and (dt_hrs < Decimal("0") or dt_hrs > Decimal("24")):
            raise DomainValidationError(f"Equipment '{eq_type}' downtime_hours must be between 0 and 24.")
        if op_hrs is not None and dt_hrs is not None and (op_hrs + dt_hrs) > Decimal("24"):
            raise DomainValidationError(
                f"Equipment '{eq_type}' operating_hours + downtime_hours cannot exceed 24 hours."
            )

        report.equipment_observations.append(
            EquipmentObservation(
                equipment_type=eq_type,
                required_count=int(req_count) if req_count is not None else None,
                available_count=avail_count,
                operating_hours=op_hrs,
                downtime_hours=dt_hrs,
                breakdown_count=breakdown_count,
                remarks=eq.get("remarks") or None,
            )
        )

    # 4. Material Observations
    report.material_observations.clear()
    db.flush()
    for mat in payload.get("material_observations") or []:
        mat_name = (mat.get("material_name") or "").strip()
        if not mat_name:
            raise DomainValidationError("material_name is required.")
        rec_qty = to_decimal_4(mat.get("quantity_received", 0))
        cons_qty = to_decimal_4(mat.get("quantity_consumed", 0))
        stock_qty = to_decimal_4(mat["closing_stock"]) if mat.get("closing_stock") is not None else None
        if rec_qty < Decimal("0") or cons_qty < Decimal("0") or (stock_qty is not None and stock_qty < Decimal("0")):
            raise DomainValidationError(f"Material quantities for '{mat_name}' cannot be negative.")

        unit = (mat.get("unit_code") or "").strip().lower()
        if unit not in SUPPORTED_MATERIAL_UNITS:
            raise DomainValidationError(
                f"Invalid material unit '{unit}'. Allowed units: {', '.join(SUPPORTED_MATERIAL_UNITS)}."
            )
        avail_status = (mat.get("availability_status") or "SUFFICIENT").strip().upper()
        if avail_status not in MATERIAL_AVAILABILITY_STATUSES:
            raise DomainValidationError(
                f"Invalid availability_status '{avail_status}'. Allowed: {', '.join(MATERIAL_AVAILABILITY_STATUSES)}."
            )

        report.material_observations.append(
            MaterialObservation(
                material_name=mat_name,
                quantity_received=rec_qty,
                quantity_consumed=cons_qty,
                closing_stock=stock_qty,
                unit_code=unit,
                availability_status=avail_status,
                remarks=mat.get("remarks") or None,
            )
        )

    # 5. Delay / Interruption Events
    report.delay_events.clear()
    db.flush()
    for ev in payload.get("delay_events") or []:
        ev_act_id = ev.get("activity_id")
        if ev_act_id is not None and int(ev_act_id) not in project_activities:
            raise DomainValidationError(
                f"Delay event activity_id {ev_act_id} does not belong to project '{project.name}'."
            )
        cat = (ev.get("category") or "").strip().upper()
        if cat not in DELAY_EVENT_CATEGORIES:
            raise DomainValidationError(f"Invalid delay event category '{ev.get('category')}'.")
        desc = (ev.get("description") or "").strip()
        if not desc:
            raise DomainValidationError("Delay event description is required.")
        dur = to_decimal_2(ev.get("duration_hours", 0))
        if dur <= Decimal("0") or dur > Decimal("24"):
            raise DomainValidationError("Delay event duration_hours must be > 0 and <= 24.")

        st: Optional[time] = ev.get("start_time")
        et: Optional[time] = ev.get("end_time")
        if st is not None and et is not None and et <= st:
            raise DomainValidationError("Delay event end_time must be after start_time.")

        report.delay_events.append(
            DelayEvent(
                activity_id=int(ev_act_id) if ev_act_id is not None else None,
                category=cat,
                description=desc,
                duration_hours=dur,
                start_time=st,
                end_time=et,
                resolved=bool(ev.get("resolved", False)),
            )
        )

    # 6. Expense Entries (Authoritative Decimal & Project Currency)
    report.expense_entries.clear()
    db.flush()
    proj_currency = (project.currency_code or "INR").upper()
    for exp in payload.get("expense_entries") or []:
        exp_act_id = exp.get("activity_id")
        if exp_act_id is not None and int(exp_act_id) not in project_activities:
            raise DomainValidationError(
                f"Expense activity_id {exp_act_id} does not belong to project '{project.name}'."
            )
        cat = (exp.get("expense_category") or "").strip().upper()
        if cat not in EXPENSE_CATEGORIES:
            raise DomainValidationError(f"Invalid expense_category '{exp.get('expense_category')}'.")
        desc = (exp.get("description") or "").strip()
        if not desc:
            raise DomainValidationError("Expense description is required.")
        amt = to_decimal_2(exp.get("amount", 0))
        if amt <= Decimal("0.00"):
            raise DomainValidationError("Expense amount must be strictly greater than zero.")

        supplied_curr = exp.get("currency_code")
        if supplied_curr is not None and supplied_curr.strip().upper() != proj_currency:
            raise DomainValidationError(
                f"Expense currency '{supplied_curr}' does not match project currency '{proj_currency}'."
            )

        supplied_date = exp.get("expense_date")
        if supplied_date is not None and supplied_date != report.report_date:
            raise DomainValidationError(
                f"Expense date ({supplied_date}) must match report_date ({report.report_date})."
            )

        report.expense_entries.append(
            ExpenseEntry(
                activity_id=int(exp_act_id) if exp_act_id is not None else None,
                expense_category=cat,
                description=desc,
                amount=amt,
                currency_code=proj_currency,
                vendor_name=(exp.get("vendor_name") or None),
                reference_number=(exp.get("reference_number") or None),
                expense_date=report.report_date,
            )
        )


def _apply_header_fields(report: DailyReport, payload: Dict[str, Any]) -> None:
    no_work = bool(payload.get("no_work_performed", False))
    no_work_reason = (payload.get("no_work_reason") or "").strip() or None
    if no_work and (not no_work_reason or len(no_work_reason) < 3):
        raise DomainValidationError(
            "An explanation (at least 3 characters) is required when no work is performed."
        )

    weather = payload.get("weather_condition")
    if weather is not None and weather.strip() not in WEATHER_CONDITIONS:
        raise DomainValidationError(f"Invalid weather_condition '{weather}'.")

    rainfall = to_decimal_2(payload["rainfall_mm"]) if payload.get("rainfall_mm") is not None else None
    if rainfall is not None and rainfall < Decimal("0"):
        raise DomainValidationError("rainfall_mm cannot be negative.")

    stoppage = (
        to_decimal_2(payload["weather_stoppage_hours"])
        if payload.get("weather_stoppage_hours") is not None
        else None
    )
    if stoppage is not None and (stoppage < Decimal("0") or stoppage > Decimal("24")):
        raise DomainValidationError("weather_stoppage_hours must be between 0 and 24.")

    report.general_remarks = (payload.get("general_remarks") or "").strip() or None
    report.no_work_performed = no_work
    report.no_work_reason = no_work_reason if no_work else None
    report.weather_condition = weather.strip() if weather else None
    report.rainfall_mm = rainfall
    report.weather_stoppage_hours = stoppage


def create_daily_report(
    db: Session,
    *,
    pm_user: User,
    payload: Dict[str, Any],
) -> DailyReport:
    """Create a DRAFT (or optionally immediately SUBMITTED) daily report atomically."""
    project = verify_pm_assigned_to_project(db, int(payload["project_id"]), pm_user)
    report_date = parse_iso_date(payload["report_date"], "report_date")
    validate_report_date_for_project(project, report_date)

    dup = (
        db.query(DailyReport.id)
        .filter(DailyReport.project_id == project.id, DailyReport.report_date == report_date)
        .first()
    )
    if dup is not None:
        raise DomainConflictError(
            f"A daily report for project '{project.name}' on {report_date.isoformat()} already exists."
        )

    submit_now = bool(payload.get("submit_now", False))
    report = DailyReport(
        project_id=project.id,
        report_date=report_date,
        submitted_by_user_id=pm_user.id,
        status="DRAFT",
        version=1,
    )
    _apply_header_fields(report, payload)
    db.add(report)
    db.flush()

    _validate_and_build_children(db, report, project, payload)

    if submit_now:
        if not report.no_work_performed and len(report.activity_progress) == 0:
            raise DomainValidationError(
                "Add at least one activity progress entry or mark 'No work performed today' before submitting."
            )
        report.status = "SUBMITTED"
        report.submitted_at = utc_now()

    action_name = "DAILY_REPORT_SUBMITTED" if submit_now else "DAILY_REPORT_CREATED"
    record_audit_event(
        db,
        actor_id=pm_user.id,
        entity_type="daily_report",
        entity_id=report.id,
        action=action_name,
        after_data={
            "project_id": project.id,
            "report_date": report_date.isoformat(),
            "status": report.status,
            "activity_count": len(report.activity_progress),
            "daily_expense_total": str(calculate_daily_expense_total(report)),
        },
    )
    return report


def update_daily_report(
    db: Session,
    *,
    report: DailyReport,
    pm_user: User,
    payload: Dict[str, Any],
) -> DailyReport:
    """Edit a DRAFT or RETURNED daily report with optimistic version locking."""
    project = verify_pm_assigned_to_project(db, report.project_id, pm_user)
    if report.status not in EDITABLE_REPORT_STATUSES:
        raise DomainConflictError(
            f"Daily report {report.id} is {report.status} and locked against Project Manager edits."
        )

    expected_ver = payload.get("expected_version")
    if expected_ver is not None and int(expected_ver) != int(report.version):
        raise DomainConflictError(
            f"Concurrent modification detected: expected version {expected_ver}, current version is {report.version}. Refresh before saving."
        )

    _apply_header_fields(report, payload)
    _validate_and_build_children(db, report, project, payload)
    report.version += 1

    record_audit_event(
        db,
        actor_id=pm_user.id,
        entity_type="daily_report",
        entity_id=report.id,
        action="DAILY_REPORT_UPDATED",
        after_data={
            "status": report.status,
            "version": report.version,
            "activity_count": len(report.activity_progress),
            "daily_expense_total": str(calculate_daily_expense_total(report)),
        },
    )
    return report


def submit_daily_report(
    db: Session,
    *,
    report: DailyReport,
    pm_user: User,
) -> DailyReport:
    """Transition a DRAFT or RETURNED report to SUBMITTED."""
    project = verify_pm_assigned_to_project(db, report.project_id, pm_user)
    if report.status not in EDITABLE_REPORT_STATUSES:
        raise DomainConflictError(f"Only DRAFT or RETURNED reports can be submitted (current: {report.status}).")

    validate_report_date_for_project(project, report.report_date)
    if report.no_work_performed and (not report.no_work_reason or len(report.no_work_reason.strip()) < 3):
        raise DomainValidationError("A reason is required when no work was performed.")
    if not report.no_work_performed and len(report.activity_progress) == 0:
        raise DomainValidationError(
            "Add at least one activity progress entry or mark 'No work performed today' before submitting."
        )

    prev_status = report.status
    report.status = "SUBMITTED"
    report.submitted_at = utc_now()
    report.version += 1

    action = "DAILY_REPORT_RESUBMITTED" if prev_status == "RETURNED" else "DAILY_REPORT_SUBMITTED"
    record_audit_event(
        db,
        actor_id=pm_user.id,
        entity_type="daily_report",
        entity_id=report.id,
        action=action,
        before_data={"status": prev_status},
        after_data={"status": "SUBMITTED", "version": report.version},
    )
    return report


def review_daily_report(
    db: Session,
    *,
    report: DailyReport,
    admin_user: User,
    review_note: Optional[str] = None,
) -> DailyReport:
    """Admin approves/reviews a SUBMITTED report without altering PM observations."""
    if report.project.organization_id != admin_user.organization_id:
        raise PermissionError("Access denied: report belongs to another organization.")
    if report.status != "SUBMITTED":
        raise DomainConflictError(f"Only SUBMITTED reports can be reviewed (current: {report.status}).")

    prev_status = report.status
    report.status = "REVIEWED"
    report.reviewed_by_user_id = admin_user.id
    report.reviewed_at = utc_now()
    if review_note is not None:
        report.review_note = review_note.strip() or None
    report.version += 1

    record_audit_event(
        db,
        actor_id=admin_user.id,
        entity_type="daily_report",
        entity_id=report.id,
        action="DAILY_REPORT_REVIEWED",
        before_data={"status": prev_status},
        after_data={"status": "REVIEWED", "review_note": report.review_note, "version": report.version},
    )
    return report


def return_daily_report(
    db: Session,
    *,
    report: DailyReport,
    admin_user: User,
    review_note: str,
) -> DailyReport:
    """Admin returns a SUBMITTED report to the Project Manager with a mandatory correction note."""
    if report.project.organization_id != admin_user.organization_id:
        raise PermissionError("Access denied: report belongs to another organization.")
    if report.status != "SUBMITTED":
        raise DomainConflictError(f"Only SUBMITTED reports can be returned for correction (current: {report.status}).")

    clean_note = (review_note or "").strip()
    if len(clean_note) < 3:
        raise DomainValidationError("A correction note (at least 3 characters) is required when returning a report.")

    prev_status = report.status
    report.status = "RETURNED"
    report.reviewed_by_user_id = admin_user.id
    report.reviewed_at = utc_now()
    report.review_note = clean_note
    report.version += 1

    record_audit_event(
        db,
        actor_id=admin_user.id,
        entity_type="daily_report",
        entity_id=report.id,
        action="DAILY_REPORT_RETURNED",
        before_data={"status": prev_status},
        after_data={"status": "RETURNED", "review_note": clean_note, "version": report.version},
    )
    return report


def calculate_daily_expense_total(report: DailyReport) -> Decimal:
    """Calculate authoritative Decimal total from expense entries."""
    total = Decimal("0.00")
    for entry in report.expense_entries or []:
        total += to_decimal_2(entry.amount)
    return total.quantize(Decimal("0.01"))


def serialize_daily_report_summary(report: DailyReport) -> Dict[str, Any]:
    total_dec = calculate_daily_expense_total(report)
    proj = report.project
    return {
        "id": report.id,
        "project_id": report.project_id,
        "project_name": proj.name if proj else "",
        "project_code": proj.project_code if proj else None,
        "currency_code": (proj.currency_code if proj else "INR") or "INR",
        "report_date": report.report_date,
        "submitted_by_user_id": report.submitted_by_user_id,
        "submitted_by_name": report.submitted_by.full_name if report.submitted_by else None,
        "status": report.status,
        "version": report.version,
        "no_work_performed": bool(report.no_work_performed),
        "activity_count": len(report.activity_progress or []),
        "interruption_count": len(report.delay_events or []),
        "expense_count": len(report.expense_entries or []),
        "daily_expense_total": float(total_dec),
        "daily_expense_total_decimal": str(total_dec),
        "review_note": report.review_note,
        "submitted_at": report.submitted_at,
        "reviewed_at": report.reviewed_at,
        "updated_at": report.updated_at,
    }


def serialize_daily_report_detail(report: DailyReport) -> Dict[str, Any]:
    summary = serialize_daily_report_summary(report)
    wf = report.workforce_observation

    return {
        **summary,
        "general_remarks": report.general_remarks,
        "no_work_reason": report.no_work_reason,
        "weather_condition": report.weather_condition,
        "rainfall_mm": float(report.rainfall_mm) if report.rainfall_mm is not None else None,
        "weather_stoppage_hours": (
            float(report.weather_stoppage_hours) if report.weather_stoppage_hours is not None else None
        ),
        "reviewed_by_user_id": report.reviewed_by_user_id,
        "reviewed_by_name": report.reviewed_by.full_name if report.reviewed_by else None,
        "created_at": report.created_at,
        "activity_progress": [
            {
                "id": ap.id,
                "activity_id": ap.activity_id,
                "activity_code": ap.activity.activity_code if ap.activity else "",
                "activity_name": ap.activity.name if ap.activity else "",
                "block_zone": ap.activity.block_zone if ap.activity else None,
                "floor_label": ap.activity.floor_label if ap.activity else None,
                "zone_label": ap.activity.zone_label if ap.activity else None,
                "planned_total_quantity": (
                    float(ap.activity.planned_total_quantity) if ap.activity else 0.0
                ),
                "completed_quantity_today": float(ap.completed_quantity_today),
                "unit_code_snapshot": ap.unit_code_snapshot,
                "work_hours": float(ap.work_hours) if ap.work_hours is not None else None,
                "remarks": ap.remarks,
            }
            for ap in (report.activity_progress or [])
        ],
        "workforce_observation": (
            {
                "id": wf.id,
                "workers_present": wf.workers_present,
                "skilled_workers_present": wf.skilled_workers_present,
                "unskilled_workers_present": wf.unskilled_workers_present,
                "actual_work_hours": float(wf.actual_work_hours) if wf.actual_work_hours is not None else None,
                "overtime_hours": float(wf.overtime_hours) if wf.overtime_hours is not None else None,
                "remarks": wf.remarks,
            }
            if wf is not None
            else None
        ),
        "equipment_observations": [
            {
                "id": eq.id,
                "equipment_type": eq.equipment_type,
                "required_count": eq.required_count,
                "available_count": eq.available_count,
                "operating_hours": float(eq.operating_hours) if eq.operating_hours is not None else None,
                "downtime_hours": float(eq.downtime_hours) if eq.downtime_hours is not None else None,
                "breakdown_count": eq.breakdown_count,
                "remarks": eq.remarks,
            }
            for eq in (report.equipment_observations or [])
        ],
        "material_observations": [
            {
                "id": m.id,
                "material_name": m.material_name,
                "quantity_received": float(m.quantity_received),
                "quantity_consumed": float(m.quantity_consumed),
                "closing_stock": float(m.closing_stock) if m.closing_stock is not None else None,
                "unit_code": m.unit_code,
                "availability_status": m.availability_status,
                "remarks": m.remarks,
            }
            for m in (report.material_observations or [])
        ],
        "delay_events": [
            {
                "id": de.id,
                "activity_id": de.activity_id,
                "activity_code": de.activity.activity_code if de.activity else None,
                "activity_name": de.activity.name if de.activity else None,
                "category": de.category,
                "description": de.description,
                "duration_hours": float(de.duration_hours),
                "start_time": de.start_time,
                "end_time": de.end_time,
                "resolved": bool(de.resolved),
                "created_at": de.created_at,
            }
            for de in (report.delay_events or [])
        ],
        "expense_entries": [
            {
                "id": ex.id,
                "activity_id": ex.activity_id,
                "activity_code": ex.activity.activity_code if ex.activity else None,
                "activity_name": ex.activity.name if ex.activity else None,
                "expense_category": ex.expense_category,
                "description": ex.description,
                "amount": float(ex.amount),
                "amount_decimal": str(to_decimal_2(ex.amount)),
                "currency_code": ex.currency_code,
                "vendor_name": ex.vendor_name,
                "reference_number": ex.reference_number,
                "expense_date": ex.expense_date,
                "created_at": ex.created_at,
            }
            for ex in (report.expense_entries or [])
        ],
    }
