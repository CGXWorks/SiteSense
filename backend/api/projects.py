"""
Projects CRUD API Router with backend RBAC and organization/assignment enforcement.
"""
from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session
from backend.database import get_db
from backend.dependencies import get_current_user, require_admin, verify_project_access
from backend.models_db import Project, ProjectAssignment, User
from backend.schemas import ProjectCreate, ProjectUpdate, ProjectResponse
from backend.services.audit_service import record_audit_event

router = APIRouter(prefix="/projects", tags=["Projects"])

ADMIN_ONLY_PROJECT_FIELDS = {
    "name",
    "location",
    "project_manager",
    "planned_start",
    "planned_completion",
    "total_workforce",
    "budget",
    "status",
    "risk_level",
}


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
    return query.order_by(Project.id.asc()).offset(skip).limit(limit).all()


@router.get("/{project_id}", response_model=ProjectResponse)
def get_project(
    project_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Retrieve a single project by ID (enforces org ownership and PM assignment)."""
    return verify_project_access(db, project_id, current_user)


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
    return project


@router.put("/{project_id}", response_model=ProjectResponse)
def update_project(
    project_id: int,
    project_in: ProjectUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """
    Update existing project details.
    Admins can update projects within their organization.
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

    before = {k: getattr(project, k) for k in update_data.keys()}
    for field, value in update_data.items():
        setattr(project, field, value)

    record_audit_event(
        db,
        actor_id=current_user.id,
        entity_type="project",
        entity_id=project.id,
        action="PROJECT_UPDATED",
        before_data=before,
        after_data=update_data,
    )
    db.commit()
    db.refresh(project)
    return project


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
