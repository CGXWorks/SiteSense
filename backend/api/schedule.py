"""
Milestone 1.3 Router: Transactional Project Setup, Baseline Schedule Versioning,
Activity CRUD, Finish-to-Start Dependencies, and Unified Schedule Overview.
"""
from decimal import Decimal
from typing import List
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import func
from sqlalchemy.orm import Session

from backend.database import get_db
from backend.dependencies import get_current_user, require_admin, verify_project_access
from backend.models_db import (
    Activity,
    ActivityBaselineVersion,
    ActivityDependency,
    Project,
    ProjectAssignment,
    ProjectBaseline,
    User,
    WorkingCalendar,
)
from backend.schemas import (
    ActivityCreate,
    ActivityDependencyCreate,
    ActivityDependencyResponse,
    ActivityListResponse,
    ActivityResponse,
    ActivityUpdate,
    ProjectAssignmentResponse,
    ProjectBaselineResponse,
    ProjectBaselineRevisionCreate,
    ProjectResponse,
    ProjectScheduleOverviewResponse,
    ProjectSetupCreate,
    ProjectSetupResult,
)
from backend.services.audit_service import record_audit_event
from backend.services.dependency_validation import (
    CircularDependencyError,
    validate_and_create_dependency,
)
from backend.services.project_setup_service import (
    SUPPORTED_ACTIVITY_STATUSES,
    DomainConflictError,
    DomainValidationError,
    check_dependency_date_contradiction,
    compute_budget_allocation,
    create_baseline_revision,
    create_project_with_setup,
    ensure_budget_within_approved,
    parse_iso_date,
    project_has_genuine_prediction,
    serialize_activity,
    serialize_project_baseline,
    serialize_working_calendar,
    to_decimal_2,
    to_decimal_4,
    validate_unit_code,
)

router = APIRouter(prefix="/projects", tags=["Project Setup & Schedule"])


def _get_approved_budget_decimal(project: Project) -> Decimal:
    if project.approved_budget_amount is not None:
        return to_decimal_2(project.approved_budget_amount)
    return to_decimal_2(project.budget or 0)


def _serialize_project_rich(db: Session, project: Project) -> ProjectResponse:
    active_pms = (
        db.query(User.full_name)
        .join(ProjectAssignment, ProjectAssignment.user_id == User.id)
        .filter(
            ProjectAssignment.project_id == project.id,
            ProjectAssignment.is_active.is_(True),
            ProjectAssignment.assignment_role == "PROJECT_MANAGER",
        )
        .all()
    )
    pm_names = [row[0] for row in active_pms]
    data = {
        "id": project.id,
        "organization_id": project.organization_id,
        "working_calendar_id": project.working_calendar_id,
        "project_code": project.project_code,
        "project_type": project.project_type,
        "description": project.description,
        "site_address": project.site_address,
        "reference_number": project.reference_number,
        "name": project.name,
        "location": project.location,
        "project_manager": pm_names[0] if pm_names else project.project_manager,
        "planned_start": project.planned_start,
        "planned_completion": project.planned_completion,
        "actual_progress": project.actual_progress,
        "planned_progress": project.planned_progress,
        "total_workforce": project.total_workforce,
        "available_workforce": project.available_workforce,
        "equipment_availability": project.equipment_availability,
        "material_availability": project.material_availability,
        "weather_condition": project.weather_condition,
        "budget": float(_get_approved_budget_decimal(project)),
        "approved_budget_amount": float(_get_approved_budget_decimal(project)),
        "currency_code": project.currency_code or "INR",
        "timezone": project.timezone or "Asia/Kolkata",
        "status": project.status,
        "lifecycle_status": project.lifecycle_status or "Active",
        "risk_level": project.risk_level,
        "has_genuine_risk": project_has_genuine_prediction(db, project.id),
        "assigned_pm_names": pm_names,
        "created_at": project.created_at,
        "updated_at": project.updated_at,
    }
    return ProjectResponse(**data)


def _serialize_dependencies(db: Session, project_id: int) -> List[ActivityDependencyResponse]:
    rows = (
        db.query(ActivityDependency)
        .filter(ActivityDependency.project_id == project_id)
        .order_by(ActivityDependency.id.asc())
        .all()
    )
    activities_by_id = {
        a.id: a
        for a in db.query(Activity).filter(Activity.project_id == project_id).all()
    }
    result: List[ActivityDependencyResponse] = []
    for dep in rows:
        pred = activities_by_id.get(dep.predecessor_activity_id)
        succ = activities_by_id.get(dep.successor_activity_id)
        if not pred or not succ:
            continue
        warning = check_dependency_date_contradiction(pred, succ)
        result.append(
            ActivityDependencyResponse(
                id=dep.id,
                project_id=dep.project_id,
                predecessor_activity_id=dep.predecessor_activity_id,
                predecessor_code=pred.activity_code,
                predecessor_name=pred.name,
                successor_activity_id=dep.successor_activity_id,
                successor_code=succ.activity_code,
                successor_name=succ.name,
                dependency_type=dep.dependency_type,
                lag_working_days=dep.lag_working_days,
                override_reason=dep.override_reason,
                date_warning=warning,
            )
        )
    return result


# ---------------------------------------------------------------------------
# Transactional Multi-Step Project Setup
# ---------------------------------------------------------------------------

@router.post("/setup", response_model=ProjectSetupResult, status_code=status.HTTP_201_CREATED)
def setup_project(
    payload: ProjectSetupCreate,
    admin_user: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    """Atomically create a construction project, initial baseline v1, activities, dependencies, and PM assignment."""
    try:
        project, baseline, warnings = create_project_with_setup(
            db,
            admin_user=admin_user,
            payload=payload.model_dump(),
        )
        db.commit()
        db.refresh(project)
        db.refresh(baseline)
    except DomainConflictError as exc:
        db.rollback()
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc)) from exc
    except PermissionError as exc:
        db.rollback()
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=str(exc)) from exc
    except (DomainValidationError, CircularDependencyError, ValueError) as exc:
        db.rollback()
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(exc)) from exc

    activities = (
        db.query(Activity)
        .filter(Activity.project_id == project.id, Activity.is_active.is_(True))
        .all()
    )
    budget_summary = compute_budget_allocation(
        _get_approved_budget_decimal(project),
        [a.budget_amount for a in activities],
    )
    return ProjectSetupResult(
        project=_serialize_project_rich(db, project),
        current_baseline=ProjectBaselineResponse(**serialize_project_baseline(baseline, db=db)),
        budget_summary=budget_summary,
        schedule_warnings=warnings,
    )


# ---------------------------------------------------------------------------
# Schedule Overview
# ---------------------------------------------------------------------------

@router.get("/{project_id}/schedule", response_model=ProjectScheduleOverviewResponse)
def get_project_schedule_overview(
    project_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Retrieve unified project schedule, baseline history, working calendar, activities, dependencies, and budget allocation."""
    project = verify_project_access(db, project_id, current_user)
    cal = (
        db.query(WorkingCalendar).filter(WorkingCalendar.id == project.working_calendar_id).first()
        if project.working_calendar_id
        else None
    )

    baselines_raw = (
        db.query(ProjectBaseline)
        .filter(ProjectBaseline.project_id == project.id)
        .order_by(ProjectBaseline.version.desc())
        .all()
    )
    baselines = [ProjectBaselineResponse(**serialize_project_baseline(b, db=db)) for b in baselines_raw]
    current_baseline = next((b for b in baselines if b.is_current), baselines[0] if baselines else None)

    activities_raw = (
        db.query(Activity)
        .filter(Activity.project_id == project.id, Activity.is_active.is_(True))
        .order_by(Activity.sort_order.asc(), Activity.id.asc())
        .all()
    )
    activities = [ActivityResponse(**serialize_activity(a, calendar=cal)) for a in activities_raw]
    dependencies = _serialize_dependencies(db, project.id)
    budget_summary = compute_budget_allocation(
        _get_approved_budget_decimal(project),
        [a.budget_amount for a in activities_raw],
    )

    warnings: List[str] = []
    proj_start = parse_iso_date(project.planned_start, "planned_start")
    proj_end = parse_iso_date(project.planned_completion, "planned_completion")
    for act in activities_raw:
        if act.baseline_start < proj_start or act.baseline_finish > proj_end:
            warnings.append(
                f"Activity '{act.activity_code}' dates ({act.baseline_start}..{act.baseline_finish}) fall outside project window ({proj_start}..{proj_end})."
            )
    for dep in dependencies:
        if dep.date_warning:
            warnings.append(
                f"{dep.date_warning} (Override: {dep.override_reason})" if dep.override_reason else dep.date_warning
            )

    assign_rows = (
        db.query(ProjectAssignment, User)
        .join(User, User.id == ProjectAssignment.user_id)
        .filter(ProjectAssignment.project_id == project.id, ProjectAssignment.is_active.is_(True))
        .all()
    )
    assigned_managers = [
        ProjectAssignmentResponse(
            id=pa.id,
            project_id=pa.project_id,
            user_id=pa.user_id,
            user_full_name=usr.full_name,
            user_email=usr.email,
            user_role=usr.role,
            assignment_role=pa.assignment_role,
            assigned_at=pa.assigned_at,
            ended_at=pa.ended_at,
            is_active=pa.is_active,
        )
        for pa, usr in assign_rows
    ]

    return ProjectScheduleOverviewResponse(
        project=_serialize_project_rich(db, project),
        working_calendar=serialize_working_calendar(cal) if cal else None,
        current_baseline=current_baseline,
        baselines=baselines,
        activities=activities,
        dependencies=dependencies,
        budget_summary=budget_summary,
        schedule_warnings=warnings,
        assigned_managers=assigned_managers,
    )


# ---------------------------------------------------------------------------
# Baseline Schedule Versioning
# ---------------------------------------------------------------------------

@router.get("/{project_id}/baselines", response_model=List[ProjectBaselineResponse])
def list_project_baselines(
    project_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """List immutable baseline version history for an authorized project."""
    project = verify_project_access(db, project_id, current_user)
    rows = (
        db.query(ProjectBaseline)
        .filter(ProjectBaseline.project_id == project.id)
        .order_by(ProjectBaseline.version.desc())
        .all()
    )
    return [ProjectBaselineResponse(**serialize_project_baseline(b, db=db)) for b in rows]


@router.post("/{project_id}/baselines", response_model=ProjectBaselineResponse, status_code=status.HTTP_201_CREATED)
def create_project_baseline_revision(
    project_id: int,
    payload: ProjectBaselineRevisionCreate,
    admin_user: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    """Create a new approved baseline version while preserving prior baseline versions."""
    project = verify_project_access(db, project_id, admin_user)
    try:
        baseline = create_baseline_revision(
            db,
            project=project,
            admin_user=admin_user,
            planned_start_date=payload.planned_start_date,
            planned_completion_date=payload.planned_completion_date,
            budget_amount=to_decimal_2(payload.budget_amount),
            currency_code=payload.currency_code,
            working_calendar_id=payload.working_calendar_id,
            reason=payload.reason,
        )
        db.commit()
        db.refresh(baseline)
    except PermissionError as exc:
        db.rollback()
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=str(exc)) from exc
    except (DomainValidationError, ValueError) as exc:
        db.rollback()
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(exc)) from exc

    return ProjectBaselineResponse(**serialize_project_baseline(baseline, db=db))


# ---------------------------------------------------------------------------
# Activity CRUD
# ---------------------------------------------------------------------------

@router.get("/{project_id}/activities", response_model=ActivityListResponse)
def list_project_activities(
    project_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """List construction activities, Finish-to-Start dependencies, and budget allocation summary."""
    project = verify_project_access(db, project_id, current_user)
    cal = (
        db.query(WorkingCalendar).filter(WorkingCalendar.id == project.working_calendar_id).first()
        if project.working_calendar_id
        else None
    )
    rows = (
        db.query(Activity)
        .filter(Activity.project_id == project.id, Activity.is_active.is_(True))
        .order_by(Activity.sort_order.asc(), Activity.id.asc())
        .all()
    )
    budget_summary = compute_budget_allocation(
        _get_approved_budget_decimal(project),
        [a.budget_amount for a in rows],
    )
    return ActivityListResponse(
        project_id=project.id,
        currency_code=project.currency_code or "INR",
        budget_summary=budget_summary,
        activities=[ActivityResponse(**serialize_activity(a, calendar=cal)) for a in rows],
        dependencies=_serialize_dependencies(db, project.id),
    )


@router.post("/{project_id}/activities", response_model=ActivityResponse, status_code=status.HTTP_201_CREATED)
def create_project_activity(
    project_id: int,
    payload: ActivityCreate,
    admin_user: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    """Add a construction activity to a project with unit, date, parent, and budget allocation checks."""
    project = verify_project_access(db, project_id, admin_user)
    cal = (
        db.query(WorkingCalendar).filter(WorkingCalendar.id == project.working_calendar_id).first()
        if project.working_calendar_id
        else None
    )

    existing_acts = (
        db.query(Activity)
        .filter(Activity.project_id == project.id, Activity.is_active.is_(True))
        .all()
    )
    code = (payload.activity_code or f"ACT-{len(existing_acts) + 1:03d}").strip().upper()
    if any(a.activity_code.upper() == code for a in existing_acts):
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"Activity code '{code}' already exists in project {project.id}.",
        )

    try:
        unit = validate_unit_code(payload.unit_code)
    except DomainValidationError as exc:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(exc)) from exc

    if not payload.is_milestone and payload.planned_total_quantity <= 0:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Planned quantity must be greater than 0 for non-milestone activities.",
        )
    if payload.baseline_finish < payload.baseline_start:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Activity planned finish cannot precede planned start.",
        )
    if payload.status not in SUPPORTED_ACTIVITY_STATUSES:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=f"Invalid activity status '{payload.status}'.",
        )

    parent_id = payload.parent_activity_id
    if parent_id is None and payload.parent_activity_code:
        parent_obj = (
            db.query(Activity)
            .filter(
                Activity.project_id == project.id,
                func.upper(Activity.activity_code) == payload.parent_activity_code.strip().upper(),
            )
            .first()
        )
        if parent_obj is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Parent activity '{payload.parent_activity_code}' not found in project.",
            )
        parent_id = parent_obj.id
    elif parent_id is not None:
        parent_obj = db.query(Activity).filter(Activity.id == parent_id, Activity.project_id == project.id).first()
        if parent_obj is None:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail="Parent activity must belong to the same project.",
            )

    new_budget = to_decimal_2(payload.budget_amount) if payload.budget_amount is not None else None
    try:
        ensure_budget_within_approved(
            _get_approved_budget_decimal(project),
            [a.budget_amount for a in existing_acts] + [new_budget],
        )
    except DomainValidationError as exc:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(exc)) from exc

    act = Activity(
        project_id=project.id,
        parent_activity_id=parent_id,
        activity_code=code,
        name=payload.name.strip(),
        description=payload.description,
        block_zone=payload.block_zone,
        floor_label=payload.floor_label,
        zone_label=payload.zone_label,
        activity_type=payload.activity_type.strip(),
        tracking_method="MILESTONE" if payload.is_milestone else "QUANTITY",
        planned_total_quantity=to_decimal_4(payload.planned_total_quantity),
        unit_code=unit,
        budget_amount=new_budget,
        currency_code=project.currency_code or "INR",
        baseline_start=payload.baseline_start,
        baseline_finish=payload.baseline_finish,
        sort_order=payload.sort_order if payload.sort_order is not None else len(existing_acts) + 1,
        status=payload.status,
        is_milestone=payload.is_milestone,
        is_active=True,
    )
    db.add(act)
    db.flush()

    current_baseline = (
        db.query(ProjectBaseline)
        .filter(ProjectBaseline.project_id == project.id, ProjectBaseline.is_current.is_(True))
        .first()
    )
    if current_baseline is not None:
        db.add(
            ActivityBaselineVersion(
                activity_id=act.id,
                project_baseline_id=current_baseline.id,
                planned_total_quantity=act.planned_total_quantity,
                unit_code=act.unit_code,
                baseline_start=act.baseline_start,
                baseline_finish=act.baseline_finish,
                budget_amount=act.budget_amount,
                weight=Decimal("1.0000"),
            )
        )

    record_audit_event(
        db,
        actor_id=admin_user.id,
        entity_type="activity",
        entity_id=act.id,
        action="ACTIVITY_CREATED",
        after_data={"project_id": project.id, "activity_code": act.activity_code, "unit_code": act.unit_code},
    )
    db.commit()
    db.refresh(act)
    return ActivityResponse(**serialize_activity(act, calendar=cal))


@router.put("/{project_id}/activities/{activity_id}", response_model=ActivityResponse)
def update_project_activity(
    project_id: int,
    activity_id: int,
    payload: ActivityUpdate,
    admin_user: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    """Update an activity within the project."""
    project = verify_project_access(db, project_id, admin_user)
    act = db.query(Activity).filter(Activity.id == activity_id, Activity.project_id == project.id).first()
    if act is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Activity not found.")

    cal = (
        db.query(WorkingCalendar).filter(WorkingCalendar.id == project.working_calendar_id).first()
        if project.working_calendar_id
        else None
    )

    data = payload.model_dump(exclude_unset=True)
    if "activity_code" in data and data["activity_code"]:
        new_code = data["activity_code"].strip().upper()
        dup = (
            db.query(Activity)
            .filter(
                Activity.project_id == project.id,
                Activity.id != act.id,
                func.upper(Activity.activity_code) == new_code,
            )
            .first()
        )
        if dup is not None:
            raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=f"Activity code '{new_code}' already exists.")
        act.activity_code = new_code

    if "unit_code" in data and data["unit_code"] is not None:
        try:
            act.unit_code = validate_unit_code(data["unit_code"])
        except DomainValidationError as exc:
            raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(exc)) from exc

    new_start = data.get("baseline_start", act.baseline_start)
    new_finish = data.get("baseline_finish", act.baseline_finish)
    if new_finish < new_start:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Activity planned finish cannot precede planned start.",
        )

    if "budget_amount" in data:
        new_budget = to_decimal_2(data["budget_amount"]) if data["budget_amount"] is not None else None
        other_budgets = [
            a.budget_amount
            for a in db.query(Activity).filter(
                Activity.project_id == project.id,
                Activity.id != act.id,
                Activity.is_active.is_(True),
            ).all()
        ]
        try:
            ensure_budget_within_approved(_get_approved_budget_decimal(project), other_budgets + [new_budget])
        except DomainValidationError as exc:
            raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(exc)) from exc
        act.budget_amount = new_budget

    for field in ("name", "description", "block_zone", "floor_label", "zone_label", "activity_type", "sort_order", "status", "is_milestone", "parent_activity_id"):
        if field in data:
            val = data[field]
            if field == "status" and val not in SUPPORTED_ACTIVITY_STATUSES:
                raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=f"Invalid activity status '{val}'.")
            if field == "parent_activity_id" and val is not None:
                if val == act.id:
                    raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail="Activity cannot be its own parent.")
                parent_ok = db.query(Activity.id).filter(Activity.id == val, Activity.project_id == project.id).first()
                if not parent_ok:
                    raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail="Parent activity not in project.")
            setattr(act, field, val)

    if "planned_total_quantity" in data and data["planned_total_quantity"] is not None:
        if not act.is_milestone and data["planned_total_quantity"] <= 0:
            raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail="Planned quantity must be > 0.")
        act.planned_total_quantity = to_decimal_4(data["planned_total_quantity"])

    act.baseline_start = new_start
    act.baseline_finish = new_finish
    db.commit()
    db.refresh(act)
    return ActivityResponse(**serialize_activity(act, calendar=cal))


@router.delete("/{project_id}/activities/{activity_id}")
def delete_project_activity(
    project_id: int,
    activity_id: int,
    admin_user: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    """Delete an activity and its dependencies."""
    project = verify_project_access(db, project_id, admin_user)
    act = db.query(Activity).filter(Activity.id == activity_id, Activity.project_id == project.id).first()
    if act is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Activity not found.")

    record_audit_event(
        db,
        actor_id=admin_user.id,
        entity_type="activity",
        entity_id=act.id,
        action="ACTIVITY_DELETED",
        before_data={"project_id": project.id, "activity_code": act.activity_code},
    )
    db.delete(act)
    db.commit()
    return {"message": f"Activity {activity_id} deleted successfully.", "id": activity_id}


# ---------------------------------------------------------------------------
# Activity Dependencies (Finish-to-Start)
# ---------------------------------------------------------------------------

@router.get("/{project_id}/dependencies", response_model=List[ActivityDependencyResponse])
def list_project_dependencies(
    project_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """List Finish-to-Start activity dependencies for an authorized project."""
    verify_project_access(db, project_id, current_user)
    return _serialize_dependencies(db, project_id)


@router.post("/{project_id}/dependencies", response_model=ActivityDependencyResponse, status_code=status.HTTP_201_CREATED)
def create_project_dependency(
    project_id: int,
    payload: ActivityDependencyCreate,
    admin_user: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    """Create a validated Finish-to-Start dependency edge inside the project."""
    verify_project_access(db, project_id, admin_user)

    existing = (
        db.query(ActivityDependency)
        .filter(
            ActivityDependency.project_id == project_id,
            ActivityDependency.predecessor_activity_id == payload.predecessor_activity_id,
            ActivityDependency.successor_activity_id == payload.successor_activity_id,
            ActivityDependency.dependency_type == payload.dependency_type,
        )
        .first()
    )
    if existing is not None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Duplicate dependency relationship already exists.",
        )

    try:
        dep = validate_and_create_dependency(
            db,
            project_id=project_id,
            predecessor_activity_id=payload.predecessor_activity_id,
            successor_activity_id=payload.successor_activity_id,
            dependency_type=payload.dependency_type,
            lag_working_days=payload.lag_working_days,
        )
    except CircularDependencyError as exc:
        db.rollback()
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(exc)) from exc
    except ValueError as exc:
        db.rollback()
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(exc)) from exc

    pred = db.query(Activity).filter(Activity.id == dep.predecessor_activity_id).first()
    succ = db.query(Activity).filter(Activity.id == dep.successor_activity_id).first()
    warning = check_dependency_date_contradiction(pred, succ)
    dep.override_reason = (payload.override_reason or "").strip() or None

    record_audit_event(
        db,
        actor_id=admin_user.id,
        entity_type="activity_dependency",
        entity_id=dep.id,
        action="DEPENDENCY_CREATED",
        after_data={
            "project_id": project_id,
            "predecessor_id": dep.predecessor_activity_id,
            "successor_id": dep.successor_activity_id,
            "override_reason": dep.override_reason,
        },
    )
    db.commit()
    db.refresh(dep)

    return ActivityDependencyResponse(
        id=dep.id,
        project_id=dep.project_id,
        predecessor_activity_id=dep.predecessor_activity_id,
        predecessor_code=pred.activity_code,
        predecessor_name=pred.name,
        successor_activity_id=dep.successor_activity_id,
        successor_code=succ.activity_code,
        successor_name=succ.name,
        dependency_type=dep.dependency_type,
        lag_working_days=dep.lag_working_days,
        override_reason=dep.override_reason,
        date_warning=warning,
    )


@router.delete("/{project_id}/dependencies/{dependency_id}")
def delete_project_dependency(
    project_id: int,
    dependency_id: int,
    admin_user: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    """Remove an activity dependency inside the project."""
    verify_project_access(db, project_id, admin_user)
    dep = (
        db.query(ActivityDependency)
        .filter(ActivityDependency.id == dependency_id, ActivityDependency.project_id == project_id)
        .first()
    )
    if dep is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Dependency not found.")

    record_audit_event(
        db,
        actor_id=admin_user.id,
        entity_type="activity_dependency",
        entity_id=dep.id,
        action="DEPENDENCY_DELETED",
        before_data={
            "project_id": project_id,
            "predecessor_id": dep.predecessor_activity_id,
            "successor_id": dep.successor_activity_id,
        },
    )
    db.delete(dep)
    db.commit()
    return {"message": f"Dependency {dependency_id} removed successfully.", "id": dependency_id}
