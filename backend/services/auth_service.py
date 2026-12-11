"""
Authentication and password hashing utilities using Argon2id (pwdlib) and PyJWT.
"""
from datetime import datetime, timedelta, timezone
import secrets
from typing import List, Optional
import jwt
from pwdlib import PasswordHash
from pwdlib.hashers.argon2 import Argon2Hasher
from sqlalchemy.orm import Session

from backend.config import (
    get_jwt_algorithm,
    get_jwt_audience,
    get_jwt_expire_minutes,
    get_jwt_issuer,
    get_jwt_secret_key,
)
from backend.models_db import Project, ProjectAssignment, User

_password_hasher = PasswordHash((Argon2Hasher(),))
# Precomputed dummy Argon2id hash to equalize timing when email does not exist.
_DUMMY_HASH = _password_hasher.hash("sitesense-dummy-timing-guard-string")


def normalize_email(email: str) -> str:
    return email.strip().lower()


def hash_password(plain_password: str) -> str:
    if not plain_password or len(plain_password) < 8:
        raise ValueError("Password must be at least 8 characters long.")
    return _password_hasher.hash(plain_password)


def verify_password(plain_password: str, password_hash: str) -> bool:
    if not plain_password or not password_hash:
        return False
    try:
        return _password_hasher.verify(plain_password, password_hash)
    except Exception:
        return False


def create_access_token(user_id: int, expires_minutes: Optional[int] = None) -> str:
    """Create a signed JWT containing user subject, issuer, audience, and expiration."""
    now = datetime.now(timezone.utc)
    ttl = expires_minutes if expires_minutes is not None else get_jwt_expire_minutes()
    exp = now + timedelta(minutes=ttl)

    payload = {
        "sub": str(user_id),
        "iss": get_jwt_issuer(),
        "aud": get_jwt_audience(),
        "iat": int(now.timestamp()),
        "nbf": int(now.timestamp()),
        "exp": int(exp.timestamp()),
        "jti": secrets.token_hex(16),
    }
    return jwt.encode(payload, get_jwt_secret_key(), algorithm=get_jwt_algorithm())


def decode_access_token(token: str) -> int:
    """Verify JWT signature, expiry, issuer, audience, and return integer user_id."""
    payload = jwt.decode(
        token,
        get_jwt_secret_key(),
        algorithms=[get_jwt_algorithm()],
        issuer=get_jwt_issuer(),
        audience=get_jwt_audience(),
        options={"require": ["exp", "sub", "iss", "aud"]},
    )
    sub = payload.get("sub")
    if sub is None:
        raise jwt.InvalidTokenError("Missing token subject.")
    try:
        return int(sub)
    except (TypeError, ValueError) as exc:
        raise jwt.InvalidTokenError("Invalid token subject.") from exc


def authenticate_user(db: Session, email: str, password: str) -> Optional[User]:
    """Verify credentials and return active User, or None on any failure without leaking email existence."""
    norm_email = normalize_email(email)
    user = db.query(User).filter(User.email == norm_email).first()
    if user is None:
        verify_password(password, _DUMMY_HASH)
        return None

    if not verify_password(password, user.password_hash):
        return None

    if not user.is_active:
        return None

    return user


def get_assigned_project_ids(db: Session, user: User) -> List[int]:
    """Return active assigned project IDs for a user within their organization."""
    rows = (
        db.query(ProjectAssignment.project_id)
        .join(Project, Project.id == ProjectAssignment.project_id)
        .filter(
            ProjectAssignment.user_id == user.id,
            ProjectAssignment.is_active.is_(True),
            Project.organization_id == user.organization_id,
        )
        .all()
    )
    return sorted({r[0] for r in rows})
