"""
Authentication router: HttpOnly cookie login/logout with CSRF protection and `/me` profile.
"""
import secrets
from fastapi import APIRouter, Depends, HTTPException, Response, status
from sqlalchemy.orm import Session

from backend.config import (
    get_auth_cookie_name,
    get_cookie_samesite,
    get_cookie_secure,
    get_csrf_cookie_name,
    get_jwt_expire_minutes,
)
from backend.database import get_db
from backend.dependencies import get_current_user
from backend.models_db import User
from backend.schemas import AuthUserResponse, LoginRequest
from backend.services.audit_service import record_audit_event
from backend.services.auth_service import (
    authenticate_user,
    create_access_token,
    get_assigned_project_ids,
)

router = APIRouter(prefix="/auth", tags=["Authentication"])


def _build_user_profile(db: Session, user: User) -> AuthUserResponse:
    return AuthUserResponse(
        id=user.id,
        organization_id=user.organization_id,
        full_name=user.full_name,
        email=user.email,
        role=user.role,
        is_active=user.is_active,
        assigned_project_ids=get_assigned_project_ids(db, user),
        created_at=user.created_at,
        updated_at=user.updated_at,
    )


@router.post("/login", response_model=AuthUserResponse)
def login(payload: LoginRequest, response: Response, db: Session = Depends(get_db)):
    """Authenticate user with email & password and issue HttpOnly JWT + CSRF cookies."""
    user = authenticate_user(db, payload.email, payload.password)
    if user is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password.",
        )

    token = create_access_token(user.id)
    csrf_token = secrets.token_urlsafe(32)
    max_age = get_jwt_expire_minutes() * 60
    secure_cookie = get_cookie_secure()
    samesite = get_cookie_samesite()

    response.set_cookie(
        key=get_auth_cookie_name(),
        value=token,
        httponly=True,
        secure=secure_cookie,
        samesite=samesite,
        max_age=max_age,
        path="/",
    )
    response.set_cookie(
        key=get_csrf_cookie_name(),
        value=csrf_token,
        httponly=False,
        secure=secure_cookie,
        samesite=samesite,
        max_age=max_age,
        path="/",
    )

    record_audit_event(
        db,
        actor_id=user.id,
        entity_type="user",
        entity_id=user.id,
        action="USER_LOGIN",
        after_data={"role": user.role},
    )
    db.commit()

    return _build_user_profile(db, user)


@router.post("/logout")
def logout(response: Response, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    """Invalidate browser authentication session by clearing auth and CSRF cookies."""
    secure_cookie = get_cookie_secure()
    samesite = get_cookie_samesite()

    response.delete_cookie(
        key=get_auth_cookie_name(),
        path="/",
        httponly=True,
        secure=secure_cookie,
        samesite=samesite,
    )
    response.delete_cookie(
        key=get_csrf_cookie_name(),
        path="/",
        httponly=False,
        secure=secure_cookie,
        samesite=samesite,
    )

    record_audit_event(
        db,
        actor_id=current_user.id,
        entity_type="user",
        entity_id=current_user.id,
        action="USER_LOGOUT",
    )
    db.commit()

    return {"message": "Logged out successfully."}


@router.get("/me", response_model=AuthUserResponse)
def get_me(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    """Return authenticated user profile and assigned project IDs (never exposes secrets)."""
    return _build_user_profile(db, current_user)
