"""
Administrator-only User Management and Project Assignment Router.
Enforces organization boundaries and records changes in `audit_events`.
"""
from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from backend.database import get_db
from backend.dependencies import require_admin
from backend.models_db import Project, ProjectAssignment, User, utc_now
from backend.schemas import (
    AdminUserCreate,
    AdminUserResponse,
    AdminUserUpdate,
    ProjectAssignmentCreate,
    ProjectAssignmentResponse,
)
from backend.services.audit_service import record_audit_event
from backend.services.auth_service import hash_password, normalize_email

router = APIRouter(prefix="/admin", tags=["Admin Management"])


def _get_org_user_or_403_404(db: Session, user_id: int, admin_user: User) -> User:
    target = db.query(User).filter(User.id == user_id).first()
    if target is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"User {user_id} not found.")
    if target.organization_id != admin_user.organization_id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access denied: user belongs to another organization.",
        )
    return target


def _get_org_project_or_403_404(db: Session, project_id: int, admin_user: User) -> Project:
    project = db.query(Project).filter(Project.id == project_id).first()
    if project is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"Project {project_id} not found.")
    if project.organization_id != admin_user.organization_id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access denied: project belongs to another organization.",
        )
    return project


def _serialize_assignment(assignment: ProjectAssignment, user: User) -> ProjectAssignmentResponse:
    return ProjectAssignmentResponse(
        id=assignment.id,
        project_id=assignment.project_id,
        user_id=assignment.user_id,
        user_full_name=user.full_name,
        user_email=user.email,
        user_role=user.role,
        assignment_role=assignment.assignment_role,
        assigned_at=assignment.assigned_at,
        ended_at=assignment.ended_at,
        is_active=assignment.is_active,
    )


# ---------------------------------------------------------------------------
# User Management
# ---------------------------------------------------------------------------

@router.get("/users", response_model=List[AdminUserResponse])
def list_users(
    role: Optional[str] = Query(None),
    is_active: Optional[bool] = Query(None),
    admin_user: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    """List users within the administrator's organization."""
    query = db.query(User).filter(User.organization_id == admin_user.organization_id)
    if role is not None:
        query = query.filter(User.role == role)
    if is_active is not None:
        query = query.filter(User.is_active.is_(is_active))
    return query.order_by(User.id.asc()).all()


@router.post("/users", response_model=AdminUserResponse, status_code=status.HTTP_201_CREATED)
def create_user(
    payload: AdminUserCreate,
    admin_user: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    """Create a Project Manager (or Admin) account inside the administrator's organization."""
    norm_email = normalize_email(payload.email)
    if "@" not in norm_email:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail="Invalid email format.")

    existing = db.query(User).filter(User.email == norm_email).first()
    if existing is not None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="An account with this email already exists.",
        )

    user = User(
        organization_id=admin_user.organization_id,
        full_name=payload.full_name.strip(),
        email=norm_email,
        password_hash=hash_password(payload.password),
        role=payload.role,
        is_active=True,
    )
    db.add(user)
    db.flush()

    record_audit_event(
        db,
        actor_id=admin_user.id,
        entity_type="user",
        entity_id=user.id,
        action="USER_CREATED",
        after_data={"email": user.email, "role": user.role, "organization_id": user.organization_id},
    )
    db.commit()
    db.refresh(user)
    return user


@router.get("/users/{user_id}", response_model=AdminUserResponse)
def get_user(
    user_id: int,
    admin_user: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    """Retrieve details of a user within the administrator's organization."""
    return _get_org_user_or_403_404(db, user_id, admin_user)


@router.patch("/users/{user_id}", response_model=AdminUserResponse)
def update_user(
    user_id: int,
    payload: AdminUserUpdate,
    admin_user: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    """Update user full name, role, or active status within the administrator's organization."""
    target = _get_org_user_or_403_404(db, user_id, admin_user)
    before = {"full_name": target.full_name, "role": target.role, "is_active": target.is_active}

    if target.id == admin_user.id and payload.is_active is False:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Administrators cannot deactivate their own active account.",
        )

    if payload.full_name is not None:
        target.full_name = payload.full_name.strip()
    if payload.role is not None:
        target.role = payload.role
    if payload.is_active is not None:
        target.is_active = payload.is_active

    record_audit_event(
        db,
        actor_id=admin_user.id,
        entity_type="user",
        entity_id=target.id,
        action="USER_UPDATED",
        before_data=before,
        after_data={"full_name": target.full_name, "role": target.role, "is_active": target.is_active},
    )
    db.commit()
    db.refresh(target)
    return target


@router.post("/users/{user_id}/deactivate", response_model=AdminUserResponse)
def deactivate_user(
    user_id: int,
    admin_user: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    """Deactivate a user and close any active project assignments."""
    target = _get_org_user_or_403_404(db, user_id, admin_user)
    if target.id == admin_user.id:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Administrators cannot deactivate their own active account.",
        )

    before = {"is_active": target.is_active}
    target.is_active = False

    now = utc_now()
    active_assignments = (
        db.query(ProjectAssignment)
        .filter(ProjectAssignment.user_id == target.id, ProjectAssignment.is_active.is_(True))
        .all()
    )
    for pa in active_assignments:
        pa.is_active = False
        pa.ended_at = now

    record_audit_event(
        db,
        actor_id=admin_user.id,
        entity_type="user",
        entity_id=target.id,
        action="USER_DEACTIVATED",
        before_data=before,
        after_data={"is_active": False, "closed_assignments": len(active_assignments)},
    )
    db.commit()
    db.refresh(target)
    return target


# ---------------------------------------------------------------------------
# Project Assignment Management
# ---------------------------------------------------------------------------

@router.get("/projects/{project_id}/assignments", response_model=List[ProjectAssignmentResponse])
def list_project_assignments(
    project_id: int,
    admin_user: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    """List active and historical assignments for a project within the admin's organization."""
    _get_org_project_or_403_404(db, project_id, admin_user)
    rows = (
        db.query(ProjectAssignment, User)
        .join(User, User.id == ProjectAssignment.user_id)
        .filter(ProjectAssignment.project_id == project_id)
        .order_by(ProjectAssignment.is_active.desc(), ProjectAssignment.assigned_at.desc())
        .all()
    )
    return [_serialize_assignment(pa, usr) for pa, usr in rows]


@router.post(
    "/projects/{project_id}/assignments",
    response_model=ProjectAssignmentResponse,
    status_code=status.HTTP_201_CREATED,
)
def assign_user_to_project(
    project_id: int,
    payload: ProjectAssignmentCreate,
    admin_user: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    """Assign an active user in the same organization to a project."""
    project = _get_org_project_or_403_404(db, project_id, admin_user)
    target_user = _get_org_user_or_403_404(db, payload.user_id, admin_user)

    if not target_user.is_active:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Inactive users cannot receive new project assignments.",
        )

    existing = (
        db.query(ProjectAssignment)
        .filter(
            ProjectAssignment.project_id == project.id,
            ProjectAssignment.user_id == target_user.id,
            ProjectAssignment.assignment_role == payload.assignment_role,
        )
        .first()
    )

    if existing is not None:
        if existing.is_active:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="User already has an active assignment for this project and role.",
            )
        # Re-activate previously closed assignment while preserving timestamp update
        existing.is_active = True
        existing.assigned_at = utc_now()
        existing.ended_at = None
        assignment = existing
    else:
        assignment = ProjectAssignment(
            project_id=project.id,
            user_id=target_user.id,
            assignment_role=payload.assignment_role,
            assigned_at=utc_now(),
            is_active=True,
        )
        db.add(assignment)
        db.flush()

    record_audit_event(
        db,
        actor_id=admin_user.id,
        entity_type="project_assignment",
        entity_id=assignment.id,
        action="PROJECT_ASSIGNED",
        after_data={
            "project_id": project.id,
            "user_id": target_user.id,
            "assignment_role": assignment.assignment_role,
        },
    )
    db.commit()
    db.refresh(assignment)
    return _serialize_assignment(assignment, target_user)


@router.delete("/projects/{project_id}/assignments/{assignment_id}")
def remove_project_assignment(
    project_id: int,
    assignment_id: int,
    admin_user: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    """Deactivate/remove a project assignment inside the admin's organization."""
    _get_org_project_or_403_404(db, project_id, admin_user)
    assignment = (
        db.query(ProjectAssignment)
        .filter(ProjectAssignment.id == assignment_id, ProjectAssignment.project_id == project_id)
        .first()
    )
    if assignment is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Assignment not found.")

    if not assignment.is_active:
        return {"message": "Assignment already inactive.", "id": assignment.id}

    assignment.is_active = False
    assignment.ended_at = utc_now()

    record_audit_event(
        db,
        actor_id=admin_user.id,
        entity_type="project_assignment",
        entity_id=assignment.id,
        action="PROJECT_ASSIGNMENT_REMOVED",
        before_data={"is_active": True, "project_id": project_id, "user_id": assignment.user_id},
        after_data={"is_active": False, "ended_at": assignment.ended_at.isoformat()},
    )
    db.commit()
    return {"message": f"Assignment {assignment_id} removed successfully.", "id": assignment_id}
