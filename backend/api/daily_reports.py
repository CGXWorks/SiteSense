"""
Milestone 2 API Routers:
- Project Manager Daily Reporting (`/api/daily-reports*`)
- Admin Daily Report Monitoring, Review & Return (`/api/admin/daily-reports*`)
"""
from datetime import date
from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session, selectinload

from backend.database import get_db
from backend.dependencies import get_current_user, require_admin, verify_project_access
from backend.models_db import DailyReport, Project, ProjectAssignment, User
from backend.schemas import (
    DailyReportCreate,
    DailyReportDetailResponse,
    DailyReportReturnRequest,
    DailyReportReviewRequest,
    DailyReportSummaryResponse,
    DailyReportUpdate,
)
from backend.services.daily_report_service import (
    DAILY_REPORT_STATUSES,
    DELAY_EVENT_CATEGORIES,
    EXPENSE_CATEGORIES,
    MATERIAL_AVAILABILITY_STATUSES,
    SUPPORTED_MATERIAL_UNITS,
    WEATHER_CONDITIONS,
    create_daily_report,
    return_daily_report,
    review_daily_report,
    serialize_daily_report_detail,
    serialize_daily_report_summary,
    submit_daily_report,
    update_daily_report,
)
from backend.services.project_setup_service import DomainConflictError, DomainValidationError

pm_router = APIRouter(prefix="/daily-reports", tags=["Daily Reports (Project Manager)"])
admin_router = APIRouter(prefix="/admin/daily-reports", tags=["Daily Reports (Admin Review)"])


def _load_report_or_404(db: Session, report_id: int) -> DailyReport:
    report = (
        db.query(DailyReport)
        .options(
            selectinload(DailyReport.project),
            selectinload(DailyReport.submitted_by),
            selectinload(DailyReport.reviewed_by),
            selectinload(DailyReport.activity_progress),
            selectinload(DailyReport.workforce_observation),
            selectinload(DailyReport.equipment_observations),
            selectinload(DailyReport.material_observations),
            selectinload(DailyReport.delay_events),
            selectinload(DailyReport.expense_entries),
        )
        .filter(DailyReport.id == report_id)
        .first()
    )
    if report is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"Daily report {report_id} not found.")
    return report


@pm_router.get("/metadata")
def get_daily_report_metadata(current_user: User = Depends(get_current_user)):
    """Return configured categories, weather options, units, and report statuses."""
    return {
        "statuses": list(DAILY_REPORT_STATUSES),
        "weather_conditions": list(WEATHER_CONDITIONS),
        "material_availability_statuses": list(MATERIAL_AVAILABILITY_STATUSES),
        "material_units": list(SUPPORTED_MATERIAL_UNITS),
        "delay_event_categories": list(DELAY_EVENT_CATEGORIES),
        "expense_categories": list(EXPENSE_CATEGORIES),
    }


@pm_router.get("", response_model=List[DailyReportSummaryResponse])
def list_daily_reports(
    project_id: Optional[int] = Query(None, gt=0),
    status_filter: Optional[str] = Query(None, alias="status"),
    from_date: Optional[date] = Query(None),
    to_date: Optional[date] = Query(None),
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=500),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """List daily reports scoped to Admin's organization or PM's active project assignments."""
    query = (
        db.query(DailyReport)
        .join(Project, Project.id == DailyReport.project_id)
        .options(
            selectinload(DailyReport.project),
            selectinload(DailyReport.submitted_by),
            selectinload(DailyReport.activity_progress),
            selectinload(DailyReport.delay_events),
            selectinload(DailyReport.expense_entries),
        )
        .filter(Project.organization_id == current_user.organization_id)
    )

    if current_user.role != "ADMIN":
        query = query.join(
            ProjectAssignment,
            (ProjectAssignment.project_id == Project.id)
            & (ProjectAssignment.user_id == current_user.id)
            & (ProjectAssignment.is_active.is_(True)),
        )

    if project_id is not None:
        verify_project_access(db, project_id, current_user)
        query = query.filter(DailyReport.project_id == project_id)
    if status_filter is not None:
        query = query.filter(DailyReport.status == status_filter.strip().upper())
    if from_date is not None:
        query = query.filter(DailyReport.report_date >= from_date)
    if to_date is not None:
        query = query.filter(DailyReport.report_date <= to_date)

    rows = (
        query.order_by(DailyReport.report_date.desc(), DailyReport.id.desc())
        .offset(skip)
        .limit(limit)
        .all()
    )
    return [serialize_daily_report_summary(r) for r in rows]


@pm_router.get("/{report_id}", response_model=DailyReportDetailResponse)
def get_daily_report(
    report_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Retrieve a single daily report with all child entries (enforces project assignment/org RBAC)."""
    report = _load_report_or_404(db, report_id)
    verify_project_access(db, report.project_id, current_user)
    return serialize_daily_report_detail(report)


@pm_router.post("", response_model=DailyReportDetailResponse, status_code=status.HTTP_201_CREATED)
def create_pm_daily_report(
    payload: DailyReportCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Create a DRAFT (or immediately SUBMITTED) daily report for an assigned project."""
    try:
        report = create_daily_report(db, pm_user=current_user, payload=payload.model_dump())
        db.commit()
    except LookupError as exc:
        db.rollback()
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    except PermissionError as exc:
        db.rollback()
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=str(exc)) from exc
    except DomainConflictError as exc:
        db.rollback()
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc)) from exc
    except DomainValidationError as exc:
        db.rollback()
        raise HTTPException(status_code=422, detail=str(exc)) from exc

    reloaded = _load_report_or_404(db, report.id)
    return serialize_daily_report_detail(reloaded)


@pm_router.put("/{report_id}", response_model=DailyReportDetailResponse)
def update_pm_daily_report(
    report_id: int,
    payload: DailyReportUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Update a DRAFT or RETURNED daily report atomically with optimistic version guard."""
    report = _load_report_or_404(db, report_id)
    try:
        update_daily_report(db, report=report, pm_user=current_user, payload=payload.model_dump())
        db.commit()
    except LookupError as exc:
        db.rollback()
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    except PermissionError as exc:
        db.rollback()
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=str(exc)) from exc
    except DomainConflictError as exc:
        db.rollback()
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc)) from exc
    except DomainValidationError as exc:
        db.rollback()
        raise HTTPException(status_code=422, detail=str(exc)) from exc

    reloaded = _load_report_or_404(db, report.id)
    return serialize_daily_report_detail(reloaded)


@pm_router.post("/{report_id}/submit", response_model=DailyReportDetailResponse)
def submit_pm_daily_report(
    report_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Submit a DRAFT or RETURNED report for Admin review."""
    report = _load_report_or_404(db, report_id)
    try:
        submit_daily_report(db, report=report, pm_user=current_user)
        db.commit()
    except LookupError as exc:
        db.rollback()
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    except PermissionError as exc:
        db.rollback()
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=str(exc)) from exc
    except DomainConflictError as exc:
        db.rollback()
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc)) from exc
    except DomainValidationError as exc:
        db.rollback()
        raise HTTPException(status_code=422, detail=str(exc)) from exc

    reloaded = _load_report_or_404(db, report.id)
    return serialize_daily_report_detail(reloaded)


# ---------------------------------------------------------------------------
# Admin Daily Report Monitoring & Review Workflow
# ---------------------------------------------------------------------------

@admin_router.get("", response_model=List[DailyReportSummaryResponse])
def admin_list_daily_reports(
    project_id: Optional[int] = Query(None, gt=0),
    submitted_by_user_id: Optional[int] = Query(None, gt=0),
    report_date: Optional[date] = Query(None),
    from_date: Optional[date] = Query(None),
    to_date: Optional[date] = Query(None),
    status_filter: Optional[str] = Query(None, alias="status"),
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=500),
    admin_user: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    """Admin organization-wide daily reports listing with filters."""
    query = (
        db.query(DailyReport)
        .join(Project, Project.id == DailyReport.project_id)
        .options(
            selectinload(DailyReport.project),
            selectinload(DailyReport.submitted_by),
            selectinload(DailyReport.activity_progress),
            selectinload(DailyReport.delay_events),
            selectinload(DailyReport.expense_entries),
        )
        .filter(Project.organization_id == admin_user.organization_id)
    )

    if project_id is not None:
        verify_project_access(db, project_id, admin_user)
        query = query.filter(DailyReport.project_id == project_id)
    if submitted_by_user_id is not None:
        query = query.filter(DailyReport.submitted_by_user_id == submitted_by_user_id)
    if report_date is not None:
        query = query.filter(DailyReport.report_date == report_date)
    if from_date is not None:
        query = query.filter(DailyReport.report_date >= from_date)
    if to_date is not None:
        query = query.filter(DailyReport.report_date <= to_date)
    if status_filter is not None:
        query = query.filter(DailyReport.status == status_filter.strip().upper())

    rows = (
        query.order_by(DailyReport.report_date.desc(), DailyReport.id.desc())
        .offset(skip)
        .limit(limit)
        .all()
    )
    return [serialize_daily_report_summary(r) for r in rows]


@admin_router.get("/{report_id}", response_model=DailyReportDetailResponse)
def admin_get_daily_report(
    report_id: int,
    admin_user: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    """Admin inspection of an organization daily report."""
    report = _load_report_or_404(db, report_id)
    if report.project.organization_id != admin_user.organization_id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access denied: report belongs to another organization.",
        )
    return serialize_daily_report_detail(report)


@admin_router.post("/{report_id}/review", response_model=DailyReportDetailResponse)
def admin_review_daily_report(
    report_id: int,
    payload: DailyReportReviewRequest,
    admin_user: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    """Mark a SUBMITTED report as REVIEWED without overwriting Project Manager observations."""
    report = _load_report_or_404(db, report_id)
    try:
        review_daily_report(db, report=report, admin_user=admin_user, review_note=payload.review_note)
        db.commit()
    except PermissionError as exc:
        db.rollback()
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=str(exc)) from exc
    except DomainConflictError as exc:
        db.rollback()
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc)) from exc

    reloaded = _load_report_or_404(db, report.id)
    return serialize_daily_report_detail(reloaded)


@admin_router.post("/{report_id}/return", response_model=DailyReportDetailResponse)
def admin_return_daily_report(
    report_id: int,
    payload: DailyReportReturnRequest,
    admin_user: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    """Return a SUBMITTED report to the Project Manager with a required correction note."""
    report = _load_report_or_404(db, report_id)
    try:
        return_daily_report(db, report=report, admin_user=admin_user, review_note=payload.review_note)
        db.commit()
    except PermissionError as exc:
        db.rollback()
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=str(exc)) from exc
    except DomainConflictError as exc:
        db.rollback()
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc)) from exc
    except DomainValidationError as exc:
        db.rollback()
        raise HTTPException(status_code=422, detail=str(exc)) from exc

    reloaded = _load_report_or_404(db, report.id)
    return serialize_daily_report_detail(reloaded)
