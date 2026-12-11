"""
Controlled one-time initial Admin & Organization bootstrap script.
Usage (env vars):
  SITESENSE_BOOTSTRAP_ADMIN_EMAIL=...
  SITESENSE_BOOTSTRAP_ADMIN_PASSWORD=...
  SITESENSE_BOOTSTRAP_ADMIN_NAME=...
  SITESENSE_BOOTSTRAP_ORG_NAME=...
  python -m backend.bootstrap_admin

Or interactive prompt:
  python -m backend.bootstrap_admin --interactive
"""
import argparse
import getpass
import os
import re
import sys
from typing import Tuple
from sqlalchemy.orm import Session

from backend.config import get_default_currency, get_default_timezone
from backend.database import get_db_session
from backend.models_db import Organization, Project, User
from backend.services.audit_service import record_audit_event
from backend.services.auth_service import hash_password, normalize_email


class BootstrapAlreadyCompletedError(RuntimeError):
    """Raised when an initial ADMIN user already exists."""


def _slugify(name: str) -> str:
    slug = re.sub(r"[^a-z0-9]+", "-", name.strip().lower()).strip("-")
    return slug or "default-organization"


def bootstrap_initial_admin(
    db: Session,
    *,
    email: str,
    password: str,
    full_name: str,
    org_name: str = "SiteSense Organization",
) -> Tuple[Organization, User]:
    """
    One-time creation of the initial Organization and ADMIN account.
    Refuses execution if any ADMIN user already exists.
    Links any pre-existing unassigned projects (`organization_id IS NULL`) to the initial organization.
    """
    existing_admin = db.query(User).filter(User.role == "ADMIN").first()
    if existing_admin is not None:
        raise BootstrapAlreadyCompletedError(
            "Initial administrator already exists. Bootstrap is disabled."
        )

    norm_email = normalize_email(email)
    if "@" not in norm_email or len(norm_email) < 5:
        raise ValueError("A valid administrator email address is required.")
    if not full_name or not full_name.strip():
        raise ValueError("Administrator full_name is required.")

    existing_email = db.query(User).filter(User.email == norm_email).first()
    if existing_email is not None:
        raise ValueError(f"A user with email '{norm_email}' already exists.")

    slug = _slugify(org_name)
    org = db.query(Organization).filter(Organization.slug == slug).first()
    if org is None:
        org = Organization(
            name=org_name.strip(),
            slug=slug,
            default_currency=get_default_currency(),
            default_timezone=get_default_timezone(),
            is_active=True,
        )
        db.add(org)
        db.flush()

    admin_user = User(
        organization_id=org.id,
        email=norm_email,
        full_name=full_name.strip(),
        password_hash=hash_password(password),
        role="ADMIN",
        is_active=True,
    )
    db.add(admin_user)
    db.flush()

    # Adopt existing legacy un-scoped projects into the initial organization cleanly.
    adopted_count = (
        db.query(Project)
        .filter(Project.organization_id.is_(None))
        .update({"organization_id": org.id, "created_by": admin_user.id}, synchronize_session=False)
    )

    record_audit_event(
        db,
        actor_id=admin_user.id,
        entity_type="user",
        entity_id=admin_user.id,
        action="INITIAL_ADMIN_BOOTSTRAPPED",
        after_data={
            "organization_id": org.id,
            "email": admin_user.email,
            "role": admin_user.role,
            "adopted_projects_count": adopted_count,
        },
    )
    db.commit()
    db.refresh(org)
    db.refresh(admin_user)
    return org, admin_user


def main() -> int:
    parser = argparse.ArgumentParser(description="SiteSense one-time initial Admin bootstrap")
    parser.add_argument("--interactive", action="store_true", help="Prompt interactively for bootstrap credentials")
    args = parser.parse_args()

    if args.interactive:
        org_name = input("Organization name [SiteSense Organization]: ").strip() or "SiteSense Organization"
        full_name = input("Initial Admin full name: ").strip()
        email = input("Initial Admin email: ").strip()
        password = getpass.getpass("Initial Admin password (min 8 chars): ")
    else:
        org_name = os.environ.get("SITESENSE_BOOTSTRAP_ORG_NAME", "SiteSense Organization").strip()
        full_name = os.environ.get("SITESENSE_BOOTSTRAP_ADMIN_NAME", "").strip()
        email = os.environ.get("SITESENSE_BOOTSTRAP_ADMIN_EMAIL", "").strip()
        password = os.environ.get("SITESENSE_BOOTSTRAP_ADMIN_PASSWORD", "")

    if not email or not password or not full_name:
        print(
            "ERROR: Missing bootstrap credentials. Set SITESENSE_BOOTSTRAP_ADMIN_EMAIL, "
            "SITESENSE_BOOTSTRAP_ADMIN_PASSWORD, and SITESENSE_BOOTSTRAP_ADMIN_NAME or pass --interactive.",
            file=sys.stderr,
        )
        return 1

    db = get_db_session()
    try:
        org, admin = bootstrap_initial_admin(
            db,
            email=email,
            password=password,
            full_name=full_name,
            org_name=org_name,
        )
        print(f"Bootstrapped organization id={org.id} ('{org.name}') and initial ADMIN id={admin.id} ('{admin.email}').")
        return 0
    except BootstrapAlreadyCompletedError as exc:
        print(f"REJECTED: {exc}", file=sys.stderr)
        return 2
    except Exception as exc:
        db.rollback()
        print(f"FAILED: {exc}", file=sys.stderr)
        return 1
    finally:
        db.close()


if __name__ == "__main__":
    raise SystemExit(main())
