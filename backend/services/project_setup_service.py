"""
Milestone 1.3 Domain Services: Working Calendars, Admin Project Setup,
Baseline Schedule Versioning, Activity Management, and Budget Allocation Validation.
All business rules and Decimal/calendar calculations live here rather than route handlers or React.
"""
import json
from datetime import date, datetime, timedelta, timezone as dt_timezone
from decimal import Decimal
from typing import Any, Dict, Iterable, List, Optional, Tuple
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError
from sqlalchemy import func
from sqlalchemy.orm import Session

from backend.models_db import (
    Activity,
    ActivityBaselineVersion,
    ActivityDependency,
    Organization,
    PredictionHistory,
    Project,
    ProjectAssignment,
    ProjectBaseline,
    User,
    WorkingCalendar,
    utc_now,
)
from backend.services.audit_service import record_audit_event
from backend.services.dependency_validation import (
    CircularDependencyError,
    validate_and_create_dependency,
)

SUPPORTED_CURRENCIES = ("INR", "USD", "EUR", "GBP", "AED", "SGD", "AUD", "CAD", "JPY")
SUPPORTED_UNITS = ("m3", "m2", "m", "kg", "tonnes", "numbers", "units", "lots")
SUPPORTED_PROJECT_TYPES = ("Residential", "Commercial", "Industrial", "Infrastructure", "Institutional", "Other")
SUPPORTED_LIFECYCLE_STATUSES = ("Planning", "Active", "On Hold", "Completed", "Cancelled")
SUPPORTED_ACTIVITY_STATUSES = ("Planned", "In Progress", "Completed", "On Hold")

WEEKDAY_NAMES = {
    0: "Monday",
    1: "Tuesday",
    2: "Wednesday",
    3: "Thursday",
    4: "Friday",
    5: "Saturday",
    6: "Sunday",
}


class DomainValidationError(ValueError):
    """Raised when business/domain validation fails cleanly (maps to HTTP 400/422)."""


class DomainConflictError(ValueError):
    """Raised on uniqueness/conflict errors (maps to HTTP 409)."""


def to_decimal_2(value: Any) -> Decimal:
    return Decimal(str(value)).quantize(Decimal("0.01"))


def to_decimal_4(value: Any) -> Decimal:
    return Decimal(str(value)).quantize(Decimal("0.0001"))


def validate_currency_code(code: str) -> str:
    cleaned = (code or "").strip().upper()
    if cleaned not in SUPPORTED_CURRENCIES:
        raise DomainValidationError(
            f"Unsupported currency '{code}'. Supported ISO 4217 codes: {', '.join(SUPPORTED_CURRENCIES)}."
        )
    return cleaned


def validate_unit_code(unit: str) -> str:
    cleaned = (unit or "").strip().lower()
    if cleaned not in SUPPORTED_UNITS:
        raise DomainValidationError(
            f"Unsupported unit '{unit}'. Allowed units: {', '.join(SUPPORTED_UNITS)}."
        )
    return cleaned


def validate_timezone_name(tz_name: str) -> str:
    cleaned = (tz_name or "").strip()
    if not cleaned:
        raise DomainValidationError("Timezone is required.")
    try:
        ZoneInfo(cleaned)
    except ZoneInfoNotFoundError as exc:
        raise DomainValidationError(f"Invalid IANA timezone '{cleaned}'.") from exc
    return cleaned


def parse_iso_date(val: Any, field_name: str) -> date:
    if isinstance(val, date) and not isinstance(val, datetime):
        return val
    if not isinstance(val, str) or not val.strip():
        raise DomainValidationError(f"{field_name} must be a valid YYYY-MM-DD date.")
    try:
        return date.fromisoformat(val.strip()[:10])
    except ValueError as exc:
        raise DomainValidationError(f"{field_name} ('{val}') is not a valid ISO YYYY-MM-DD date.") from exc


def validate_project_dates(start_val: Any, completion_val: Any) -> Tuple[date, date]:
    start_dt = parse_iso_date(start_val, "planned_start")
    end_dt = parse_iso_date(completion_val, "planned_completion")
    if end_dt <= start_dt:
        raise DomainValidationError("Planned completion date must be after planned start date.")
    return start_dt, end_dt


# ---------------------------------------------------------------------------
# Working Calendars
# ---------------------------------------------------------------------------

def validate_calendar_inputs(
    working_weekdays: Optional[List[int]],
    weekend_days: Optional[List[int]],
    holidays: Optional[List[str]],
    work_hours_per_day: Decimal,
    timezone_name: str,
) -> Tuple[List[int], List[int], List[str], Decimal, str]:
    tz = validate_timezone_name(timezone_name)
    hours = to_decimal_2(work_hours_per_day)
    if hours <= Decimal("0") or hours > Decimal("24"):
        raise DomainValidationError("work_hours_per_day must be > 0 and <= 24.")

    if working_weekdays is not None:
        if len(set(working_weekdays)) != len(working_weekdays):
            raise DomainValidationError("Duplicate weekdays provided in working_weekdays.")
        for d in working_weekdays:
            if d not in WEEKDAY_NAMES:
                raise DomainValidationError(f"Invalid weekday index '{d}'. Expected 0 (Monday) through 6 (Sunday).")
        if not working_weekdays:
            raise DomainValidationError("A working calendar must have at least one working weekday.")
        clean_working = sorted(working_weekdays)
        clean_weekend = sorted(set(range(7)) - set(clean_working))
    else:
        raw_weekend = [6] if weekend_days is None else weekend_days
        if len(set(raw_weekend)) != len(raw_weekend):
            raise DomainValidationError("Duplicate weekdays provided in weekend_days.")
        for d in raw_weekend:
            if d not in WEEKDAY_NAMES:
                raise DomainValidationError(f"Invalid weekday index '{d}'. Expected 0 (Monday) through 6 (Sunday).")
        clean_weekend = sorted(raw_weekend)
        clean_working = sorted(set(range(7)) - set(clean_weekend))
        if not clean_working:
            raise DomainValidationError("A working calendar must leave at least one working weekday.")

    clean_holidays: List[str] = []
    seen_holidays = set()
    for raw_h in holidays or []:
        parsed = parse_iso_date(raw_h, "holiday date")
        iso = parsed.isoformat()
        if iso in seen_holidays:
            raise DomainValidationError(f"Duplicate holiday date '{iso}' is not allowed.")
        seen_holidays.add(iso)
        clean_holidays.append(iso)
    clean_holidays.sort()

    return clean_working, clean_weekend, clean_holidays, hours, tz


def serialize_working_calendar(cal: WorkingCalendar) -> Dict[str, Any]:
    try:
        weekend_days = sorted({int(x) for x in json.loads(cal.weekend_days_json or "[6]") if 0 <= int(x) <= 6})
    except (ValueError, TypeError):
        weekend_days = [6]
    try:
        holidays = json.loads(cal.holidays_json or "[]")
    except (ValueError, TypeError):
        holidays = []
    working_weekdays = sorted(set(range(7)) - set(weekend_days))
    return {
        "id": cal.id,
        "organization_id": cal.organization_id,
        "name": cal.name,
        "timezone": cal.timezone,
        "workdays_per_week": cal.workdays_per_week,
        "work_hours_per_day": float(cal.work_hours_per_day),
        "working_weekdays": working_weekdays,
        "weekend_days": weekend_days,
        "holidays": holidays,
        "is_default": bool(cal.is_default),
        "created_at": cal.created_at,
        "updated_at": cal.updated_at,
    }


def ensure_org_default_calendar(db: Session, organization_id: Optional[int]) -> WorkingCalendar:
    """Return the organization's default calendar or create a configurable Mon-Sat default."""
    if organization_id is None:
        raise DomainValidationError("Organization context is required for working calendar resolution.")

    default_cal = (
        db.query(WorkingCalendar)
        .filter(WorkingCalendar.organization_id == organization_id, WorkingCalendar.is_default.is_(True))
        .first()
    )
    if default_cal is not None:
        return default_cal

    existing_any = (
        db.query(WorkingCalendar)
        .filter(WorkingCalendar.organization_id == organization_id)
        .order_by(WorkingCalendar.id.asc())
        .first()
    )
    if existing_any is not None:
        existing_any.is_default = True
        db.flush()
        return existing_any

    org = db.query(Organization).filter(Organization.id == organization_id).first()
    org_tz = org.default_timezone if org else "Asia/Kolkata"

    cal = WorkingCalendar(
        organization_id=organization_id,
        name="Standard Construction Calendar (Mon-Sat)",
        timezone=org_tz,
        workdays_per_week=6,
        work_hours_per_day=Decimal("8.00"),
        weekend_days_json="[6]",
        holidays_json="[]",
        is_default=True,
    )
    db.add(cal)
    db.flush()
    return cal


def count_working_days(
    calendar: Optional[WorkingCalendar],
    start_date: date,
    end_date: date,
) -> int:
    """Count inclusive working days between start_date and end_date excluding calendar weekends and holidays."""
    if end_date < start_date:
        return 0
    if calendar is None:
        weekend_set = {6}
        holiday_set: set[str] = set()
    else:
        try:
            weekend_set = {int(x) for x in json.loads(calendar.weekend_days_json or "[6]")}
        except (ValueError, TypeError):
            weekend_set = {6}
        try:
            holiday_set = set(json.loads(calendar.holidays_json or "[]"))
        except (ValueError, TypeError):
            holiday_set = set()

    working_days = 0
    cursor = start_date
    while cursor <= end_date:
        if cursor.weekday() not in weekend_set and cursor.isoformat() not in holiday_set:
            working_days += 1
        cursor += timedelta(days=1)
    return working_days


# ---------------------------------------------------------------------------
# Budget Allocation Validation
# ---------------------------------------------------------------------------

def compute_budget_allocation(
    approved_budget: Decimal,
    activity_budgets: Iterable[Optional[Decimal]],
) -> Dict[str, Any]:
    approved = to_decimal_2(approved_budget)
    allocated = Decimal("0.00")
    for amt in activity_budgets:
        if amt is not None:
            amt_dec = to_decimal_2(amt)
            if amt_dec < Decimal("0.00"):
                raise DomainValidationError("Activity budget cannot be negative.")
            allocated += amt_dec
    unallocated = approved - allocated
    return {
        "approved_budget": float(approved),
        "allocated_budget": float(allocated),
        "unallocated_budget": float(unallocated),
        "exceeds_budget": allocated > approved,
    }


def ensure_budget_within_approved(
    approved_budget: Decimal,
    activity_budgets: Iterable[Optional[Decimal]],
) -> Dict[str, Any]:
    summary = compute_budget_allocation(approved_budget, activity_budgets)
    if summary["exceeds_budget"]:
        raise DomainValidationError(
            f"Allocated activity budgets ({summary['allocated_budget']:.2f}) exceed the approved project budget ({summary['approved_budget']:.2f})."
        )
    return summary


# ---------------------------------------------------------------------------
# Project Setup, Baselines, Activities & Dependencies
# ---------------------------------------------------------------------------

def check_dependency_date_contradiction(
    predecessor: Activity,
    successor: Activity,
) -> Optional[str]:
    """Return warning message if successor is planned to start before predecessor finishes."""
    if successor.baseline_start < predecessor.baseline_finish:
        return (
            f"Schedule date contradiction (FS): '{successor.name}' starts {successor.baseline_start.isoformat()} "
            f"before predecessor '{predecessor.name}' finishes {predecessor.baseline_finish.isoformat()}."
        )
    return None


def _snapshot_activities_to_baseline(
    db: Session,
    project_baseline_id: int,
    activities: List[Activity],
    approved_budget: Decimal,
) -> None:
    for act in activities:
        weight = Decimal("1.0000")
        if approved_budget > Decimal("0.00") and act.budget_amount is not None:
            weight = (to_decimal_2(act.budget_amount) / approved_budget).quantize(Decimal("0.0001"))
        snap = ActivityBaselineVersion(
            activity_id=act.id,
            project_baseline_id=project_baseline_id,
            planned_total_quantity=act.planned_total_quantity,
            unit_code=act.unit_code,
            baseline_start=act.baseline_start,
            baseline_finish=act.baseline_finish,
            budget_amount=act.budget_amount,
            weight=weight,
        )
        db.add(snap)


def _resolve_active_pm_in_org(
    db: Session,
    user_id: int,
    organization_id: int,
) -> User:
    target = db.query(User).filter(User.id == user_id).first()
    if target is None:
        raise DomainValidationError(f"Project Manager user {user_id} not found.")
    if target.organization_id != organization_id:
        raise PermissionError("Cannot assign a Project Manager from another organization.")
    if not target.is_active:
        raise DomainValidationError("Cannot assign an inactive user as Project Manager.")
    if target.role != "PROJECT_MANAGER":
        raise DomainValidationError("Assigned user must have the PROJECT_MANAGER role.")
    return target


def create_project_with_setup(
    db: Session,
    *,
    admin_user: User,
    payload: Dict[str, Any],
) -> Tuple[Project, ProjectBaseline, List[str]]:
    """
    Atomically create a Project, initial ProjectBaseline (v1), Activities, ActivityDependencies,
    ActivityBaselineVersions, optional ProjectAssignment, and AuditEvent inside a single DB transaction.
    Caller controls final commit/rollback so any failure leaves zero partial records.
    """
    org_id = admin_user.organization_id
    if org_id is None:
        raise DomainValidationError("Administrator must belong to an organization.")

    name = (payload.get("name") or "").strip()
    if not name:
        raise DomainValidationError("Project name is required.")

    project_code = (payload.get("project_code") or "").strip().upper()
    if not project_code:
        raise DomainValidationError("Project code is required.")

    existing_code = (
        db.query(Project)
        .filter(
            Project.organization_id == org_id,
            func.upper(Project.project_code) == project_code,
        )
        .first()
    )
    if existing_code is not None:
        raise DomainConflictError(f"Project code '{project_code}' already exists in your organization.")

    currency_code = validate_currency_code(payload.get("currency_code", "INR"))
    timezone_name = validate_timezone_name(payload.get("timezone", "Asia/Kolkata"))
    approved_budget = to_decimal_2(payload.get("approved_budget_amount", 0))
    if approved_budget < Decimal("0.00"):
        raise DomainValidationError("Approved budget must be non-negative.")

    start_dt, end_dt = validate_project_dates(payload.get("planned_start"), payload.get("planned_completion"))

    lifecycle_status = (payload.get("lifecycle_status") or "Planning").strip()
    if lifecycle_status not in SUPPORTED_LIFECYCLE_STATUSES:
        raise DomainValidationError(
            f"Invalid lifecycle_status '{lifecycle_status}'. Allowed: {', '.join(SUPPORTED_LIFECYCLE_STATUSES)}."
        )

    pm_user: Optional[User] = None
    pm_user_id = payload.get("project_manager_user_id")
    if pm_user_id is not None:
        pm_user = _resolve_active_pm_in_org(db, int(pm_user_id), org_id)

    if lifecycle_status == "Active" and pm_user is None:
        raise DomainValidationError(
            "An eligible active Project Manager must be assigned before setting a project to Active."
        )

    cal_id = payload.get("working_calendar_id")
    if cal_id is not None:
        calendar = db.query(WorkingCalendar).filter(WorkingCalendar.id == int(cal_id)).first()
        if calendar is None:
            raise DomainValidationError(f"Working calendar {cal_id} not found.")
        if calendar.organization_id != org_id:
            raise PermissionError("Cannot use a working calendar belonging to another organization.")
    else:
        calendar = ensure_org_default_calendar(db, org_id)

    project = Project(
        organization_id=org_id,
        working_calendar_id=calendar.id,
        created_by=admin_user.id,
        project_code=project_code,
        name=name,
        project_type=(payload.get("project_type") or "Commercial").strip(),
        location=(payload.get("location") or "").strip(),
        description=(payload.get("description") or None),
        site_address=(payload.get("site_address") or None),
        reference_number=(payload.get("reference_number") or None),
        project_manager=pm_user.full_name if pm_user else "Unassigned",
        planned_start=start_dt.isoformat(),
        planned_completion=end_dt.isoformat(),
        timezone=timezone_name,
        currency_code=currency_code,
        approved_budget_amount=approved_budget,
        budget=float(approved_budget),
        lifecycle_status=lifecycle_status,
        status=lifecycle_status if lifecycle_status in {"Active", "Completed", "On Hold"} else "Active",
        risk_level="Low",
        actual_progress=0.0,
        planned_progress=0.0,
        total_workforce=0,
        available_workforce=0,
        equipment_availability=100.0,
        material_availability=100.0,
        weather_condition="Good",
    )
    db.add(project)
    db.flush()

    baseline = ProjectBaseline(
        project_id=project.id,
        working_calendar_id=calendar.id,
        version=1,
        effective_from=start_dt,
        approved_at=utc_now(),
        approved_by=admin_user.id,
        approval_status="APPROVED",
        reason=(payload.get("baseline_reason") or "Initial approved project baseline"),
        planned_start_date=start_dt,
        planned_completion_date=end_dt,
        budget_amount=approved_budget,
        currency_code=currency_code,
        is_current=True,
    )
    db.add(baseline)
    db.flush()

    raw_activities = payload.get("activities") or []
    created_by_code: Dict[str, Activity] = {}
    created_by_client_key: Dict[str, Activity] = {}
    created_activities: List[Activity] = []
    warnings: List[str] = []

    for idx, act_in in enumerate(raw_activities):
        code = (act_in.get("activity_code") or f"ACT-{idx + 1:03d}").strip().upper()
        if code in created_by_code:
            raise DomainConflictError(f"Duplicate activity_code '{code}' within project setup.")
        unit = validate_unit_code(act_in.get("unit_code", ""))
        qty = to_decimal_4(act_in.get("planned_total_quantity", 0))
        is_milestone = bool(act_in.get("is_milestone", False))
        if not is_milestone and qty <= Decimal("0"):
            raise DomainValidationError(f"Activity '{code}' must have a positive planned quantity.")
        act_start = parse_iso_date(act_in.get("baseline_start"), f"activities[{idx}].baseline_start")
        act_finish = parse_iso_date(act_in.get("baseline_finish"), f"activities[{idx}].baseline_finish")
        if act_finish < act_start:
            raise DomainValidationError(f"Activity '{code}' finish date cannot precede its start date.")
        if act_start < start_dt or act_finish > end_dt:
            warnings.append(
                f"Activity '{code}' dates ({act_start.isoformat()}..{act_finish.isoformat()}) extend beyond project window ({start_dt.isoformat()}..{end_dt.isoformat()})."
            )

        act_budget = to_decimal_2(act_in["budget_amount"]) if act_in.get("budget_amount") is not None else None
        if act_budget is not None and act_budget < Decimal("0"):
            raise DomainValidationError(f"Activity '{code}' budget cannot be negative.")

        parent_id = None
        parent_code = (act_in.get("parent_activity_code") or "").strip().upper()
        if parent_code:
            parent_obj = created_by_code.get(parent_code)
            if parent_obj is None:
                raise DomainValidationError(
                    f"Parent activity code '{parent_code}' for '{code}' must be declared earlier in the list."
                )
            parent_id = parent_obj.id

        act_status = (act_in.get("status") or "Planned").strip()
        if act_status not in SUPPORTED_ACTIVITY_STATUSES:
            raise DomainValidationError(f"Invalid activity status '{act_status}' for '{code}'.")

        activity = Activity(
            project_id=project.id,
            parent_activity_id=parent_id,
            activity_code=code,
            name=(act_in.get("name") or "").strip(),
            description=act_in.get("description"),
            block_zone=(act_in.get("block_zone") or None),
            floor_label=(act_in.get("floor_label") or None),
            zone_label=(act_in.get("zone_label") or None),
            activity_type=(act_in.get("activity_type") or "CONSTRUCTION").strip(),
            tracking_method="MILESTONE" if is_milestone else "QUANTITY",
            planned_total_quantity=qty,
            unit_code=unit,
            budget_amount=act_budget,
            currency_code=currency_code,
            baseline_start=act_start,
            baseline_finish=act_finish,
            sort_order=int(act_in.get("sort_order") if act_in.get("sort_order") is not None else idx + 1),
            status=act_status,
            is_milestone=is_milestone,
            is_active=True,
        )
        db.add(activity)
        db.flush()
        created_by_code[code] = activity
        if act_in.get("client_key"):
            created_by_client_key[str(act_in["client_key"])] = activity
        created_activities.append(activity)

    # Budget allocation invariant
    ensure_budget_within_approved(approved_budget, [a.budget_amount for a in created_activities])

    # Snapshot activities into baseline v1
    _snapshot_activities_to_baseline(db, baseline.id, created_activities, approved_budget)

    # Create Finish-to-Start dependencies via cycle validator
    seen_edges = set()
    for dep_in in payload.get("dependencies") or []:
        pred_key = str(dep_in.get("predecessor_key") or dep_in.get("predecessor_code") or "").strip()
        succ_key = str(dep_in.get("successor_key") or dep_in.get("successor_code") or "").strip()
        pred_act = created_by_client_key.get(pred_key) or created_by_code.get(pred_key.upper())
        succ_act = created_by_client_key.get(succ_key) or created_by_code.get(succ_key.upper())
        if pred_act is None or succ_act is None:
            raise DomainValidationError(f"Dependency references unknown activity ('{pred_key}' -> '{succ_key}').")

        edge_pair = (pred_act.id, succ_act.id)
        if edge_pair in seen_edges:
            raise DomainConflictError(f"Duplicate dependency {pred_act.activity_code} -> {succ_act.activity_code}.")
        seen_edges.add(edge_pair)

        dep = validate_and_create_dependency(
            db,
            project_id=project.id,
            predecessor_activity_id=pred_act.id,
            successor_activity_id=succ_act.id,
            dependency_type=dep_in.get("dependency_type", "FS"),
            lag_working_days=int(dep_in.get("lag_working_days") or 0),
        )
        override_reason = (dep_in.get("override_reason") or "").strip() or None
        dep.override_reason = override_reason
        conflict_warning = check_dependency_date_contradiction(pred_act, succ_act)
        if conflict_warning:
            if override_reason:
                warnings.append(f"{conflict_warning} (Override noted: {override_reason})")
            else:
                warnings.append(conflict_warning)

    if pm_user is not None:
        assignment = ProjectAssignment(
            project_id=project.id,
            user_id=pm_user.id,
            assignment_role="PROJECT_MANAGER",
            is_active=True,
        )
        db.add(assignment)

    record_audit_event(
        db,
        actor_id=admin_user.id,
        entity_type="project",
        entity_id=project.id,
        action="PROJECT_SETUP_CREATED",
        after_data={
            "project_code": project.project_code,
            "organization_id": org_id,
            "approved_budget_amount": str(approved_budget),
            "currency_code": currency_code,
            "baseline_version": baseline.version,
            "activity_count": len(created_activities),
            "pm_user_id": pm_user.id if pm_user else None,
        },
    )
    return project, baseline, warnings


def create_baseline_revision(
    db: Session,
    *,
    project: Project,
    admin_user: User,
    planned_start_date: date,
    planned_completion_date: date,
    budget_amount: Decimal,
    currency_code: str,
    working_calendar_id: Optional[int],
    reason: str,
) -> ProjectBaseline:
    """Create a new versioned ProjectBaseline without mutating previous approved baselines."""
    clean_reason = (reason or "").strip()
    if len(clean_reason) < 3:
        raise DomainValidationError("A revision reason (at least 3 characters) is required for baseline revisions.")

    if planned_completion_date <= planned_start_date:
        raise DomainValidationError("Planned completion date must be after planned start date.")

    budget_dec = to_decimal_2(budget_amount)
    if budget_dec < Decimal("0.00"):
        raise DomainValidationError("Approved baseline budget must be non-negative.")

    curr = validate_currency_code(currency_code)

    cal_id = working_calendar_id if working_calendar_id is not None else project.working_calendar_id
    if cal_id is not None:
        cal = db.query(WorkingCalendar).filter(WorkingCalendar.id == cal_id).first()
        if cal is None:
            raise DomainValidationError(f"Working calendar {cal_id} not found.")
        if cal.organization_id != project.organization_id:
            raise PermissionError("Cannot assign a working calendar from another organization.")

    active_activities = (
        db.query(Activity)
        .filter(Activity.project_id == project.id, Activity.is_active.is_(True))
        .all()
    )
    ensure_budget_within_approved(budget_dec, [a.budget_amount for a in active_activities])

    existing_baselines = (
        db.query(ProjectBaseline)
        .filter(ProjectBaseline.project_id == project.id)
        .order_by(ProjectBaseline.version.desc())
        .all()
    )
    next_version = (existing_baselines[0].version + 1) if existing_baselines else 1
    for b in existing_baselines:
        if b.is_current:
            b.is_current = False

    new_baseline = ProjectBaseline(
        project_id=project.id,
        working_calendar_id=cal_id,
        version=next_version,
        effective_from=datetime.now(dt_timezone.utc).date(),
        approved_at=utc_now(),
        approved_by=admin_user.id,
        approval_status="APPROVED",
        reason=clean_reason,
        planned_start_date=planned_start_date,
        planned_completion_date=planned_completion_date,
        budget_amount=budget_dec,
        currency_code=curr,
        is_current=True,
    )
    db.add(new_baseline)
    db.flush()

    _snapshot_activities_to_baseline(db, new_baseline.id, active_activities, budget_dec)

    project.planned_start = planned_start_date.isoformat()
    project.planned_completion = planned_completion_date.isoformat()
    project.approved_budget_amount = budget_dec
    project.budget = float(budget_dec)
    project.currency_code = curr
    if cal_id is not None:
        project.working_calendar_id = cal_id

    record_audit_event(
        db,
        actor_id=admin_user.id,
        entity_type="project_baseline",
        entity_id=new_baseline.id,
        action="BASELINE_REVISION_CREATED",
        after_data={
            "project_id": project.id,
            "version": new_baseline.version,
            "planned_start_date": planned_start_date.isoformat(),
            "planned_completion_date": planned_completion_date.isoformat(),
            "budget_amount": str(budget_dec),
            "currency_code": curr,
            "reason": clean_reason,
        },
    )
    return new_baseline


def serialize_project_baseline(
    b: ProjectBaseline,
    *,
    db: Session,
    calendar: Optional[WorkingCalendar] = None,
) -> Dict[str, Any]:
    approved_by_name = None
    if b.approved_by is not None:
        usr = db.query(User).filter(User.id == b.approved_by).first()
        approved_by_name = usr.full_name if usr else None
    cal = calendar
    if cal is None and b.working_calendar_id is not None:
        cal = db.query(WorkingCalendar).filter(WorkingCalendar.id == b.working_calendar_id).first()

    planned_working_days = count_working_days(cal, b.planned_start_date, b.planned_completion_date)
    return {
        "id": b.id,
        "project_id": b.project_id,
        "working_calendar_id": b.working_calendar_id,
        "working_calendar_name": cal.name if cal else None,
        "version": b.version,
        "effective_from": b.effective_from,
        "approved_at": b.approved_at,
        "approved_by": b.approved_by,
        "approved_by_name": approved_by_name,
        "approval_status": b.approval_status,
        "reason": b.reason,
        "planned_start_date": b.planned_start_date,
        "planned_completion_date": b.planned_completion_date,
        "planned_working_days": planned_working_days,
        "budget_amount": float(b.budget_amount),
        "currency_code": b.currency_code,
        "is_current": bool(b.is_current),
        "created_at": b.created_at,
    }


def serialize_activity(act: Activity, calendar: Optional[WorkingCalendar] = None) -> Dict[str, Any]:
    return {
        "id": act.id,
        "project_id": act.project_id,
        "parent_activity_id": act.parent_activity_id,
        "activity_code": act.activity_code,
        "name": act.name,
        "description": act.description,
        "block_zone": act.block_zone,
        "floor_label": act.floor_label,
        "zone_label": act.zone_label,
        "activity_type": act.activity_type,
        "tracking_method": act.tracking_method,
        "planned_total_quantity": float(act.planned_total_quantity),
        "unit_code": act.unit_code,
        "budget_amount": float(act.budget_amount) if act.budget_amount is not None else None,
        "currency_code": act.currency_code,
        "baseline_start": act.baseline_start,
        "baseline_finish": act.baseline_finish,
        "planned_working_days": count_working_days(calendar, act.baseline_start, act.baseline_finish),
        "sort_order": act.sort_order,
        "status": act.status,
        "is_milestone": bool(act.is_milestone),
        "is_active": bool(act.is_active),
        "created_at": act.created_at,
        "updated_at": act.updated_at,
    }


def project_has_genuine_prediction(db: Session, project_id: int) -> bool:
    return (
        db.query(PredictionHistory.id)
        .filter(PredictionHistory.project_id == project_id)
        .first()
        is not None
    )
