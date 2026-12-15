"""
Projects CRUD API Router with backend RBAC and organization/assignment enforcement.
"""
from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import func
from sqlalchemy.orm import Session
from backend.database import get_db
from backend.dependencies import get_current_user, require_admin, verify_project_access
from backend.models_db import Activity, Project, ProjectAssignment, User, WorkingCalendar
from backend.schemas import ProjectCreate, ProjectUpdate, ProjectResponse
from backend.services.audit_service import record_audit_event
from backend.services.project_setup_service import (
    SUPPORTED_LIFECYCLE_STATUSES,
    DomainValidationError,
    ensure_budget_within_approved,
    project_has_genuine_prediction,
    to_decimal_2,
    validate_currency_code,
    validate_project_dates,
    validate_timezone_name,
)

router = APIRouter(prefix="/projects", tags=["Projects"])

ADMIN_ONLY_PROJECT_FIELDS = {
    "name",
    "project_code",
    "project_type",
    "description",
    "site_address",
    "reference_number",
    "location",
    "project_manager",
    "planned_start",
    "planned_completion",
    "total_workforce",
    "budget",
    "approved_budget_amount",
    "currency_code",
    "timezone",
    "working_calendar_id",
    "status",
    "lifecycle_status",
    "risk_level",
}


def _enrich_project_response(db: Session, project: Project) -> ProjectResponse:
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
    approved_amt = (
        float(project.approved_budget_amount)
        if project.approved_budget_amount is not None
        else float(project.budget or 0.0)
    )
    return ProjectResponse(
        id=project.id,
        organization_id=project.organization_id,
        working_calendar_id=project.working_calendar_id,
        project_code=project.project_code,
        project_type=project.project_type,
        description=project.description,
        site_address=project.site_address,
        reference_number=project.reference_number,
        name=project.name,
        location=project.location,
        project_manager=pm_names[0] if pm_names else project.project_manager,
        planned_start=project.planned_start,
        planned_completion=project.planned_completion,
        actual_progress=project.actual_progress,
        planned_progress=project.planned_progress,
        total_workforce=project.total_workforce,
        available_workforce=project.available_workforce,
        equipment_availability=project.equipment_availability,
        material_availability=project.material_availability,
        weather_condition=project.weather_condition,
        budget=approved_amt,
        approved_budget_amount=approved_amt,
        currency_code=project.currency_code or "INR",
        timezone=project.timezone or "Asia/Kolkata",
        status=project.status,
        lifecycle_status=project.lifecycle_status or "Active",
        risk_level=project.risk_level,
        has_genuine_risk=project_has_genuine_prediction(db, project.id),
        assigned_pm_names=pm_names,
        created_at=project.created_at,
        updated_at=project.updated_at,
    )


def _scoped_projects_query(db: Session, current_user: User):
    query = db.query(Project).filter(Project.organization_id == current_user.organization_id)
    if current_user.role != "ADMIN":
        query = query.join(
            ProjectAssignment,
            (ProjectAssignment.project_id == Project.id)
            & (ProjectAssignment.user_id == current_user.id)
            & (ProjectAssignment.is_active.is_(True)),
        )
    return query


@router.get("", response_model=List[ProjectResponse])
def get_projects(
    status_filter: Optional[str] = Query(
        None, alias="status", description="Filter by status (Active, At Risk, Completed, On Hold)"
    ),
    risk_level: Optional[str] = Query(None, description="Filter by risk (Low, Medium, High)"),
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=500),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Retrieve organization projects (Admin) or assigned projects only (Project Manager)."""
    query = _scoped_projects_query(db, current_user)
    if status_filter:
        query = query.filter(Project.status.ilike(status_filter))
    if risk_level:
        query = query.filter(Project.risk_level.ilike(risk_level))
    rows = query.order_by(Project.id.asc()).offset(skip).limit(limit).all()
    return [_enrich_project_response(db, p) for p in rows]


@router.get("/{project_id}", response_model=ProjectResponse)
def get_project(
    project_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Retrieve a single project by ID (enforces org ownership and PM assignment)."""
    project = verify_project_access(db, project_id, current_user)
    return _enrich_project_response(db, project)


@router.post("", response_model=ProjectResponse, status_code=201)
def create_project(
    project_in: ProjectCreate,
    admin_user: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    """Create a new construction project inside the administrator's organization."""
    project = Project(
        **project_in.model_dump(),
        organization_id=admin_user.organization_id,
        created_by=admin_user.id,
    )
    db.add(project)
    db.flush()

    record_audit_event(
        db,
        actor_id=admin_user.id,
        entity_type="project",
        entity_id=project.id,
        action="PROJECT_CREATED",
        after_data={"name": project.name, "organization_id": project.organization_id},
    )
    db.commit()
    db.refresh(project)
    return _enrich_project_response(db, project)


@router.put("/{project_id}", response_model=ProjectResponse)
def update_project(
    project_id: int,
    project_in: ProjectUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """
    Update existing project details.
    Admins can update projects within their organization (with domain constraints).
    Project Managers can only update assigned projects and cannot modify Admin-only setup fields.
    """
    project = verify_project_access(db, project_id, current_user)
    update_data = project_in.model_dump(exclude_unset=True)

    if current_user.role != "ADMIN":
        disallowed = sorted(set(update_data.keys()) & ADMIN_ONLY_PROJECT_FIELDS)
        if disallowed:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Project Managers cannot modify Admin-only project fields: {', '.join(disallowed)}.",
            )

    try:
        if "project_code" in update_data and update_data["project_code"] is not None:
            clean_code = update_data["project_code"].strip().upper()
            if not clean_code:
                raise DomainValidationError("Project code cannot be empty.")
            dup = (
                db.query(Project)
                .filter(
                    Project.organization_id == project.organization_id,
                    Project.id != project.id,
                    func.upper(Project.project_code) == clean_code,
                )
                .first()
            )
            if dup is not None:
                raise HTTPException(
                    status_code=status.HTTP_409_CONFLICT,
                    detail=f"Project code '{clean_code}' already exists in your organization.",
                )
            update_data["project_code"] = clean_code

        if "currency_code" in update_data and update_data["currency_code"] is not None:
            update_data["currency_code"] = validate_currency_code(update_data["currency_code"])

        if "timezone" in update_data and update_data["timezone"] is not None:
            update_data["timezone"] = validate_timezone_name(update_data["timezone"])

        if "working_calendar_id" in update_data and update_data["working_calendar_id"] is not None:
            cal = db.query(WorkingCalendar).filter(WorkingCalendar.id == update_data["working_calendar_id"]).first()
            if cal is None:
                raise DomainValidationError("Working calendar not found.")
            if cal.organization_id != project.organization_id:
                raise HTTPException(
                    status_code=status.HTTP_403_FORBIDDEN,
                    detail="Cannot assign a working calendar from another organization.",
                )

        if "planned_start" in update_data or "planned_completion" in update_data:
            new_start = update_data.get("planned_start", project.planned_start)
            new_end = update_data.get("planned_completion", project.planned_completion)
            validate_project_dates(new_start, new_end)

        if "approved_budget_amount" in update_data or "budget" in update_data:
            raw_budget = update_data.get("approved_budget_amount", update_data.get("budget"))
            dec_budget = to_decimal_2(raw_budget)
            if dec_budget < 0:
                raise DomainValidationError("Approved budget must be non-negative.")
            act_budgets = [
                a.budget_amount
                for a in db.query(Activity).filter(Activity.project_id == project.id, Activity.is_active.is_(True)).all()
            ]
            ensure_budget_within_approved(dec_budget, act_budgets)
            update_data["approved_budget_amount"] = dec_budget
            update_data["budget"] = float(dec_budget)

        if "lifecycle_status" in update_data and update_data["lifecycle_status"] is not None:
            new_ls = update_data["lifecycle_status"].strip()
            if new_ls not in SUPPORTED_LIFECYCLE_STATUSES:
                raise DomainValidationError(f"Invalid lifecycle_status '{new_ls}'.")
            if new_ls == "Active" and (project.lifecycle_status or "Planning") != "Active":
                has_active_pm = (
                    db.query(ProjectAssignment.id)
                    .join(User, User.id == ProjectAssignment.user_id)
                    .filter(
                        ProjectAssignment.project_id == project.id,
                        ProjectAssignment.is_active.is_(True),
                        ProjectAssignment.assignment_role == "PROJECT_MANAGER",
                        User.is_active.is_(True),
                    )
                    .first()
                )
                if has_active_pm is None:
                    raise DomainValidationError(
                        "An active Project Manager must be assigned before setting a project to Active."
                    )
            update_data["lifecycle_status"] = new_ls
            if new_ls in {"Active", "Completed", "On Hold"}:
                update_data.setdefault("status", new_ls)
    except DomainValidationError as exc:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(exc)) from exc

    before = {
        k: (str(getattr(project, k)) if k == "approved_budget_amount" and getattr(project, k) is not None else getattr(project, k))
        for k in update_data.keys()
    }
    for field, value in update_data.items():
        setattr(project, field, value)

    audit_after = {
        k: (str(v) if k == "approved_budget_amount" else v)
        for k, v in update_data.items()
    }
    record_audit_event(
        db,
        actor_id=current_user.id,
        entity_type="project",
        entity_id=project.id,
        action="PROJECT_UPDATED",
        before_data=before,
        after_data=audit_after,
    )
    db.commit()
    db.refresh(project)
    return _enrich_project_response(db, project)


@router.delete("/{project_id}")
def delete_project(
    project_id: int,
    admin_user: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    """Delete a project within the admin's organization."""
    project = verify_project_access(db, project_id, admin_user)

    record_audit_event(
        db,
        actor_id=admin_user.id,
        entity_type="project",
        entity_id=project.id,
        action="PROJECT_DELETED",
        before_data={"name": project.name, "organization_id": project.organization_id},
    )
    db.delete(project)
    db.commit()
    return {"message": f"Project {project_id} deleted successfully", "id": project_id}
