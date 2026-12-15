"""
Working Calendars & Project Setup Metadata API Router.
"""
import json
from typing import List
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from backend.database import get_db
from backend.dependencies import get_current_user, require_admin
from backend.models_db import Project, User, WorkingCalendar
from backend.schemas import WorkingCalendarCreate, WorkingCalendarResponse, WorkingCalendarUpdate
from backend.services.audit_service import record_audit_event
from backend.services.project_setup_service import (
    SUPPORTED_ACTIVITY_STATUSES,
    SUPPORTED_CURRENCIES,
    SUPPORTED_LIFECYCLE_STATUSES,
    SUPPORTED_PROJECT_TYPES,
    SUPPORTED_UNITS,
    WEEKDAY_NAMES,
    DomainValidationError,
    ensure_org_default_calendar,
    serialize_working_calendar,
    validate_calendar_inputs,
)

router = APIRouter(prefix="/calendars", tags=["Working Calendars"])


def _get_org_calendar_or_403_404(db: Session, calendar_id: int, current_user: User) -> WorkingCalendar:
    cal = db.query(WorkingCalendar).filter(WorkingCalendar.id == calendar_id).first()
    if cal is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"Working calendar {calendar_id} not found.")
    if cal.organization_id != current_user.organization_id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access denied: working calendar belongs to another organization.",
        )
    return cal


@router.get("/metadata")
def get_setup_metadata(current_user: User = Depends(get_current_user)):
    """Return configured currencies, physical quantity units, project types, lifecycle statuses, and weekday labels."""
    return {
        "currencies": list(SUPPORTED_CURRENCIES),
        "units": list(SUPPORTED_UNITS),
        "project_types": list(SUPPORTED_PROJECT_TYPES),
        "lifecycle_statuses": list(SUPPORTED_LIFECYCLE_STATUSES),
        "activity_statuses": list(SUPPORTED_ACTIVITY_STATUSES),
        "weekdays": [{"index": k, "label": v} for k, v in WEEKDAY_NAMES.items()],
    }


@router.get("", response_model=List[WorkingCalendarResponse])
def list_working_calendars(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """List working calendars for the current user's organization (ensuring a configurable default exists)."""
    if current_user.organization_id is None:
        return []
    calendars = (
        db.query(WorkingCalendar)
        .filter(WorkingCalendar.organization_id == current_user.organization_id)
        .order_by(WorkingCalendar.is_default.desc(), WorkingCalendar.id.asc())
        .all()
    )
    if not calendars:
        default_cal = ensure_org_default_calendar(db, current_user.organization_id)
        db.commit()
        db.refresh(default_cal)
        calendars = [default_cal]
    return [serialize_working_calendar(c) for c in calendars]


@router.post("", response_model=WorkingCalendarResponse, status_code=status.HTTP_201_CREATED)
def create_working_calendar(
    payload: WorkingCalendarCreate,
    admin_user: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    """Create a working calendar inside the administrator's organization."""
    if admin_user.organization_id is None:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Admin has no organization.")

    try:
        working_weekdays, weekend_days, holidays, hours, tz = validate_calendar_inputs(
            payload.working_weekdays,
            payload.weekend_days,
            payload.holidays,
            payload.work_hours_per_day,
            payload.timezone,
        )
    except DomainValidationError as exc:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(exc)) from exc

    if payload.is_default:
        db.query(WorkingCalendar).filter(
            WorkingCalendar.organization_id == admin_user.organization_id,
            WorkingCalendar.is_default.is_(True),
        ).update({"is_default": False})

    cal = WorkingCalendar(
        organization_id=admin_user.organization_id,
        name=payload.name.strip(),
        timezone=tz,
        workdays_per_week=len(working_weekdays),
        work_hours_per_day=hours,
        weekend_days_json=json.dumps(weekend_days),
        holidays_json=json.dumps(holidays),
        is_default=payload.is_default,
    )
    db.add(cal)
    db.flush()

    record_audit_event(
        db,
        actor_id=admin_user.id,
        entity_type="working_calendar",
        entity_id=cal.id,
        action="WORKING_CALENDAR_CREATED",
        after_data={"name": cal.name, "timezone": cal.timezone, "workdays_per_week": cal.workdays_per_week},
    )
    db.commit()
    db.refresh(cal)
    return serialize_working_calendar(cal)


@router.put("/{calendar_id}", response_model=WorkingCalendarResponse)
def update_working_calendar(
    calendar_id: int,
    payload: WorkingCalendarUpdate,
    admin_user: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    """Update an existing organization working calendar."""
    cal = _get_org_calendar_or_403_404(db, calendar_id, admin_user)
    existing = serialize_working_calendar(cal)

    new_working_weekdays = payload.working_weekdays
    new_weekend_days = payload.weekend_days
    if new_working_weekdays is None and new_weekend_days is None:
        new_working_weekdays = existing["working_weekdays"]

    try:
        working_weekdays, weekend_days, holidays, hours, tz = validate_calendar_inputs(
            new_working_weekdays,
            new_weekend_days,
            payload.holidays if payload.holidays is not None else existing["holidays"],
            payload.work_hours_per_day if payload.work_hours_per_day is not None else existing["work_hours_per_day"],
            payload.timezone if payload.timezone is not None else existing["timezone"],
        )
    except DomainValidationError as exc:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(exc)) from exc

    if payload.is_default is True:
        db.query(WorkingCalendar).filter(
            WorkingCalendar.organization_id == admin_user.organization_id,
            WorkingCalendar.id != cal.id,
            WorkingCalendar.is_default.is_(True),
        ).update({"is_default": False})

    cal.name = payload.name.strip() if payload.name is not None else cal.name
    cal.timezone = tz
    cal.workdays_per_week = len(working_weekdays)
    cal.work_hours_per_day = hours
    cal.weekend_days_json = json.dumps(weekend_days)
    cal.holidays_json = json.dumps(holidays)
    if payload.is_default is not None:
        cal.is_default = payload.is_default

    record_audit_event(
        db,
        actor_id=admin_user.id,
        entity_type="working_calendar",
        entity_id=cal.id,
        action="WORKING_CALENDAR_UPDATED",
        after_data={"name": cal.name, "timezone": cal.timezone, "holidays_count": len(holidays)},
    )
    db.commit()
    db.refresh(cal)
    return serialize_working_calendar(cal)


@router.delete("/{calendar_id}")
def delete_working_calendar(
    calendar_id: int,
    admin_user: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    """Delete an unused non-default organization working calendar."""
    cal = _get_org_calendar_or_403_404(db, calendar_id, admin_user)
    in_use = db.query(Project.id).filter(Project.working_calendar_id == cal.id).first()
    if in_use is not None:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Cannot delete working calendar that is assigned to one or more projects.",
        )
    if cal.is_default:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Set another calendar as default before deleting the organization default calendar.",
        )

    db.delete(cal)
    db.commit()
    return {"message": f"Working calendar {calendar_id} deleted successfully.", "id": calendar_id}
