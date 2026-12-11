"""
FastAPI authentication and Role-Based Access Control (RBAC) dependencies.
Always loads the user's current role, active flag, and organization from the database.
"""
import hmac
import jwt
from fastapi import Depends, HTTPException, Request, status
from sqlalchemy.orm import Session

from backend.config import get_auth_cookie_name, get_csrf_cookie_name
from backend.database import get_db
from backend.models_db import Project, ProjectAssignment, User
from backend.services.auth_service import decode_access_token

_UNSAFE_METHODS = {"POST", "PUT", "PATCH", "DELETE"}


def _extract_token_and_mode(request: Request) -> tuple[str, bool]:
    """Return (jwt_token, is_cookie_auth). Prefers HttpOnly cookie, falls back to Bearer header."""
    cookie_token = request.cookies.get(get_auth_cookie_name())
    if cookie_token:
        return cookie_token, True

    auth_header = request.headers.get("Authorization", "")
    if auth_header.lower().startswith("bearer "):
        bearer_token = auth_header[7:].strip()
        if bearer_token:
            return bearer_token, False

    raise HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Authentication required.",
    )


def _enforce_csrf_for_cookie_auth(request: Request) -> None:
    """Verify double-submit CSRF header on state-changing cookie-authenticated requests."""
    if request.method.upper() not in _UNSAFE_METHODS:
        return
    csrf_cookie = request.cookies.get(get_csrf_cookie_name(), "")
    csrf_header = request.headers.get("X-CSRF-Token", "")
    if not csrf_cookie or not csrf_header or not hmac.compare_digest(csrf_cookie, csrf_header):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="CSRF validation failed.",
        )


def get_current_user(request: Request, db: Session = Depends(get_db)) -> User:
    """Authenticate request via JWT, load User from DB, and verify account is active."""
    token, is_cookie_auth = _extract_token_and_mode(request)
    if is_cookie_auth:
        _enforce_csrf_for_cookie_auth(request)

    try:
        user_id = decode_access_token(token)
    except jwt.ExpiredSignatureError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication token has expired.",
        )
    except jwt.InvalidTokenError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid authentication token.",
        )

    user = db.query(User).filter(User.id == user_id).first()
    if user is None or not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="User account is inactive or unavailable.",
        )
    return user


def require_admin(current_user: User = Depends(get_current_user)) -> User:
    """Require authenticated active ADMIN user."""
    if current_user.role != "ADMIN":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Administrator privileges required.",
        )
    return current_user


def require_project_manager(current_user: User = Depends(get_current_user)) -> User:
    """Require authenticated active PROJECT_MANAGER user."""
    if current_user.role != "PROJECT_MANAGER":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Project Manager role required.",
        )
    return current_user


def verify_project_access(db: Session, project_id: int, current_user: User) -> Project:
    """
    Verify that `current_user` belongs to the project's organization and is either
    an ADMIN or actively assigned to `project_id`.
    """
    project = db.query(Project).filter(Project.id == project_id).first()
    if project is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Project with ID {project_id} not found.",
        )

    if current_user.organization_id is None or project.organization_id != current_user.organization_id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access denied: project belongs to another organization.",
        )

    if current_user.role == "ADMIN":
        return project

    assignment = (
        db.query(ProjectAssignment)
        .filter(
            ProjectAssignment.project_id == project.id,
            ProjectAssignment.user_id == current_user.id,
            ProjectAssignment.is_active.is_(True),
        )
        .first()
    )
    if assignment is None:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access denied: you are not assigned to this project.",
        )
    return project


def require_project_access(
    project_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> Project:
    """FastAPI path-parameter dependency ensuring project access authorization."""
    return verify_project_access(db, project_id, current_user)
