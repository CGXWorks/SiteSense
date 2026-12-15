"""
SQLAlchemy 2 ORM models for SiteSense.
Retains existing tables/columns for backward compatibility while introducing
organization/identity, working calendar, baseline, activity, dependency, and audit models.
"""
from datetime import datetime, timezone
from decimal import Decimal
from sqlalchemy import (
    Boolean,
    CheckConstraint,
    Column,
    Date,
    DateTime,
    Float,
    ForeignKey,
    Index,
    Integer,
    Numeric,
    String,
    Text,
    Time,
    UniqueConstraint,
    event,
    false as sa_false,
    true as sa_true,
)
from sqlalchemy.orm import relationship
from backend.database import Base


def utc_now() -> datetime:
    """Return timezone-aware UTC timestamp."""
    return datetime.now(timezone.utc)


def _to_decimal_2(value) -> Decimal:
    return Decimal(str(value)).quantize(Decimal("0.01"))


# ---------------------------------------------------------------------------
# Organization & Identity Foundation
# ---------------------------------------------------------------------------

class Organization(Base):
    __tablename__ = "organizations"

    id = Column(Integer, primary_key=True, autoincrement=True)
    name = Column(String(200), nullable=False)
    slug = Column(String(100), nullable=False, unique=True, index=True)
    default_currency = Column(String(3), nullable=False, default="INR", server_default="INR")
    default_timezone = Column(String(64), nullable=False, default="Asia/Kolkata", server_default="Asia/Kolkata")
    is_active = Column(Boolean, nullable=False, default=True, server_default=sa_true())
    created_at = Column(DateTime(timezone=True), nullable=False, default=utc_now)
    updated_at = Column(DateTime(timezone=True), nullable=False, default=utc_now, onupdate=utc_now)

    users = relationship("User", back_populates="organization")
    projects = relationship("Project", back_populates="organization")
    working_calendars = relationship("WorkingCalendar", back_populates="organization")


class User(Base):
    __tablename__ = "users"
    __table_args__ = (
        CheckConstraint("role IN ('ADMIN', 'PROJECT_MANAGER')", name="ck_users_role"),
    )

    id = Column(Integer, primary_key=True, autoincrement=True)
    organization_id = Column(Integer, ForeignKey("organizations.id", ondelete="SET NULL"), nullable=True, index=True)
    email = Column(String(255), nullable=False, unique=True, index=True)
    full_name = Column(String(200), nullable=False)
    password_hash = Column(String(255), nullable=False, default="", server_default="")
    role = Column(String(32), nullable=False, default="PROJECT_MANAGER", server_default="PROJECT_MANAGER")
    is_active = Column(Boolean, nullable=False, default=True, server_default=sa_true())
    created_at = Column(DateTime(timezone=True), nullable=False, default=utc_now)
    updated_at = Column(DateTime(timezone=True), nullable=False, default=utc_now, onupdate=utc_now)

    organization = relationship("Organization", back_populates="users")
    project_assignments = relationship("ProjectAssignment", back_populates="user", cascade="all, delete-orphan")


class ProjectAssignment(Base):
    __tablename__ = "project_assignments"
    __table_args__ = (
        UniqueConstraint("project_id", "user_id", "assignment_role", name="uq_project_user_assignment_role"),
        CheckConstraint("assignment_role IN ('ADMIN', 'PROJECT_MANAGER', 'VIEWER')", name="ck_assignment_role"),
        Index("ix_project_assignments_project_active", "project_id", "is_active"),
    )

    id = Column(Integer, primary_key=True, autoincrement=True)
    project_id = Column(Integer, ForeignKey("projects.id", ondelete="CASCADE"), nullable=False, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    assignment_role = Column(String(32), nullable=False, default="PROJECT_MANAGER", server_default="PROJECT_MANAGER")
    assigned_at = Column(DateTime(timezone=True), nullable=False, default=utc_now)
    ended_at = Column(DateTime(timezone=True), nullable=True)
    is_active = Column(Boolean, nullable=False, default=True, server_default=sa_true())
    created_at = Column(DateTime(timezone=True), nullable=False, default=utc_now)
    updated_at = Column(DateTime(timezone=True), nullable=False, default=utc_now, onupdate=utc_now)

    project = relationship("Project", back_populates="assignments")
    user = relationship("User", back_populates="project_assignments")


# ---------------------------------------------------------------------------
# Project & Scheduling Foundation
# ---------------------------------------------------------------------------

class WorkingCalendar(Base):
    __tablename__ = "working_calendars"
    __table_args__ = (
        CheckConstraint("workdays_per_week >= 1 AND workdays_per_week <= 7", name="ck_calendar_workdays_range"),
        CheckConstraint("work_hours_per_day > 0 AND work_hours_per_day <= 24", name="ck_calendar_workhours_range"),
    )

    id = Column(Integer, primary_key=True, autoincrement=True)
    organization_id = Column(Integer, ForeignKey("organizations.id", ondelete="SET NULL"), nullable=True, index=True)
    name = Column(String(150), nullable=False)
    timezone = Column(String(64), nullable=False, default="Asia/Kolkata", server_default="Asia/Kolkata")
    workdays_per_week = Column(Integer, nullable=False, default=6, server_default="6")
    work_hours_per_day = Column(Numeric(5, 2), nullable=False, default=Decimal("8.00"), server_default="8.00")
    weekend_days_json = Column(Text, nullable=False, default="[6]", server_default="[6]")
    holidays_json = Column(Text, nullable=False, default="[]", server_default="[]")
    is_default = Column(Boolean, nullable=False, default=False, server_default=sa_false())
    created_at = Column(DateTime(timezone=True), nullable=False, default=utc_now)
    updated_at = Column(DateTime(timezone=True), nullable=False, default=utc_now, onupdate=utc_now)

    organization = relationship("Organization", back_populates="working_calendars")
    projects = relationship("Project", back_populates="working_calendar")


class Project(Base):
    """
    Core Project table.
    Preserves all 18 original columns for existing API compatibility and adds
    organization, calendar, currency, timezone, Decimal budget, and lifecycle columns.
    """
    __tablename__ = "projects"
    __table_args__ = (
        UniqueConstraint("organization_id", "project_code", name="uq_org_project_code"),
        CheckConstraint(
            "approved_budget_amount IS NULL OR approved_budget_amount >= 0",
            name="ck_projects_approved_budget_nonneg",
        ),
    )

    id = Column(Integer, primary_key=True, autoincrement=True)
    name = Column(String, nullable=False)
    location = Column(String, nullable=False)
    project_manager = Column(String, nullable=False)
    planned_start = Column(String, nullable=False)         # "YYYY-MM-DD"
    planned_completion = Column(String, nullable=False)    # "YYYY-MM-DD"
    actual_progress = Column(Float, nullable=False, default=0.0)
    planned_progress = Column(Float, nullable=False, default=0.0)
    total_workforce = Column(Integer, nullable=False, default=0)
    available_workforce = Column(Integer, nullable=False, default=0)
    equipment_availability = Column(Float, nullable=False, default=100.0)
    material_availability = Column(Float, nullable=False, default=100.0)
    weather_condition = Column(String, nullable=False, default="Good")
    budget = Column(Float, nullable=False, default=0.0)
    status = Column(String, nullable=False, default="Active")
    risk_level = Column(String, nullable=False, default="Medium")
    created_at = Column(DateTime(timezone=True), default=utc_now)
    updated_at = Column(DateTime(timezone=True), default=utc_now, onupdate=utc_now)

    # Milestone 1.1 & 1.3 relational and multi-currency/domain extensions
    organization_id = Column(Integer, ForeignKey("organizations.id", ondelete="SET NULL"), nullable=True, index=True)
    working_calendar_id = Column(Integer, ForeignKey("working_calendars.id", ondelete="SET NULL"), nullable=True, index=True)
    created_by = Column(Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True, index=True)
    project_code = Column(String(64), nullable=True, index=True)
    project_type = Column(String(64), nullable=True)
    description = Column(Text, nullable=True)
    site_address = Column(String(255), nullable=True)
    reference_number = Column(String(100), nullable=True)
    timezone = Column(String(64), nullable=False, default="Asia/Kolkata", server_default="Asia/Kolkata")
    currency_code = Column(String(3), nullable=False, default="INR", server_default="INR")
    approved_budget_amount = Column(Numeric(18, 2), nullable=True)
    lifecycle_status = Column(String(32), nullable=False, default="Active", server_default="Active")

    # Relationships
    organization = relationship("Organization", back_populates="projects")
    working_calendar = relationship("WorkingCalendar", back_populates="projects")
    assignments = relationship("ProjectAssignment", back_populates="project", cascade="all, delete-orphan")
    baselines = relationship("ProjectBaseline", back_populates="project", cascade="all, delete-orphan")
    activities = relationship("Activity", back_populates="project", cascade="all, delete-orphan")
    daily_reports = relationship("DailyReport", back_populates="project", cascade="all, delete-orphan")
    predictions = relationship("PredictionHistory", back_populates="project", cascade="all, delete-orphan")
    simulations = relationship("SimulationHistory", back_populates="project", cascade="all, delete-orphan")


@event.listens_for(Project, "before_insert")
@event.listens_for(Project, "before_update")
def _sync_project_compatibility_fields(_mapper, _connection, target: Project):
    """Keep Decimal approved_budget_amount and float budget, and lifecycle_status synced."""
    if target.approved_budget_amount is None and target.budget is not None:
        target.approved_budget_amount = _to_decimal_2(target.budget)
    elif target.approved_budget_amount is not None:
        target.approved_budget_amount = _to_decimal_2(target.approved_budget_amount)
        if target.budget is None or target.budget == 0.0:
            target.budget = float(target.approved_budget_amount)

    if not target.lifecycle_status and target.status:
        target.lifecycle_status = "Active" if target.status == "At Risk" else target.status


class ProjectBaseline(Base):
    __tablename__ = "project_baselines"
    __table_args__ = (
        UniqueConstraint("project_id", "version", name="uq_project_baseline_version"),
        CheckConstraint("version >= 1", name="ck_project_baseline_version_pos"),
        CheckConstraint("budget_amount >= 0", name="ck_project_baseline_budget_nonneg"),
        CheckConstraint("planned_completion_date >= planned_start_date", name="ck_project_baseline_dates"),
        Index("ix_project_baselines_project_current", "project_id", "is_current"),
    )

    id = Column(Integer, primary_key=True, autoincrement=True)
    project_id = Column(Integer, ForeignKey("projects.id", ondelete="CASCADE"), nullable=False, index=True)
    working_calendar_id = Column(Integer, ForeignKey("working_calendars.id", ondelete="SET NULL"), nullable=True, index=True)
    version = Column(Integer, nullable=False, default=1)
    effective_from = Column(Date, nullable=False)
    approved_at = Column(DateTime(timezone=True), nullable=True)
    approved_by = Column(Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    approval_status = Column(String(32), nullable=False, default="APPROVED", server_default="APPROVED")
    reason = Column(Text, nullable=True)
    planned_start_date = Column(Date, nullable=False)
    planned_completion_date = Column(Date, nullable=False)
    budget_amount = Column(Numeric(18, 2), nullable=False)
    currency_code = Column(String(3), nullable=False, default="INR", server_default="INR")
    is_current = Column(Boolean, nullable=False, default=True, server_default=sa_true())
    created_at = Column(DateTime(timezone=True), nullable=False, default=utc_now)
    updated_at = Column(DateTime(timezone=True), nullable=False, default=utc_now, onupdate=utc_now)

    project = relationship("Project", back_populates="baselines")
    working_calendar = relationship("WorkingCalendar")
    activity_versions = relationship(
        "ActivityBaselineVersion", back_populates="project_baseline", cascade="all, delete-orphan"
    )


class Activity(Base):
    __tablename__ = "activities"
    __table_args__ = (
        UniqueConstraint("project_id", "activity_code", name="uq_project_activity_code"),
        CheckConstraint("planned_total_quantity >= 0", name="ck_activity_quantity_nonneg"),
        CheckConstraint("budget_amount IS NULL OR budget_amount >= 0", name="ck_activity_budget_nonneg"),
        CheckConstraint("baseline_finish >= baseline_start", name="ck_activity_baseline_dates"),
        Index("ix_activities_project_zone_floor", "project_id", "block_zone", "floor_label"),
    )

    id = Column(Integer, primary_key=True, autoincrement=True)
    project_id = Column(Integer, ForeignKey("projects.id", ondelete="CASCADE"), nullable=False, index=True)
    parent_activity_id = Column(Integer, ForeignKey("activities.id", ondelete="SET NULL"), nullable=True, index=True)
    activity_code = Column(String(64), nullable=False)
    name = Column(String(255), nullable=False)
    description = Column(Text, nullable=True)
    block_zone = Column(String(100), nullable=True)
    floor_label = Column(String(100), nullable=True)
    zone_label = Column(String(100), nullable=True)
    activity_type = Column(String(64), nullable=False, default="CONSTRUCTION", server_default="CONSTRUCTION")
    tracking_method = Column(String(32), nullable=False, default="QUANTITY", server_default="QUANTITY")
    planned_total_quantity = Column(Numeric(18, 4), nullable=False)
    unit_code = Column(String(32), nullable=False)
    budget_amount = Column(Numeric(18, 2), nullable=True)
    currency_code = Column(String(3), nullable=True)
    baseline_start = Column(Date, nullable=False)
    baseline_finish = Column(Date, nullable=False)
    sort_order = Column(Integer, nullable=False, default=0, server_default="0")
    status = Column(String(32), nullable=False, default="Planned", server_default="Planned")
    is_milestone = Column(Boolean, nullable=False, default=False, server_default=sa_false())
    is_active = Column(Boolean, nullable=False, default=True, server_default=sa_true())
    created_at = Column(DateTime(timezone=True), nullable=False, default=utc_now)
    updated_at = Column(DateTime(timezone=True), nullable=False, default=utc_now, onupdate=utc_now)

    project = relationship("Project", back_populates="activities")
    parent_activity = relationship("Activity", remote_side=[id], backref="child_activities")
    baseline_versions = relationship(
        "ActivityBaselineVersion", back_populates="activity", cascade="all, delete-orphan"
    )
    predecessor_links = relationship(
        "ActivityDependency",
        foreign_keys="ActivityDependency.successor_activity_id",
        back_populates="successor",
        cascade="all, delete-orphan",
    )
    successor_links = relationship(
        "ActivityDependency",
        foreign_keys="ActivityDependency.predecessor_activity_id",
        back_populates="predecessor",
        cascade="all, delete-orphan",
    )


class ActivityDependency(Base):
    __tablename__ = "activity_dependencies"
    __table_args__ = (
        UniqueConstraint("predecessor_activity_id", "successor_activity_id", "dependency_type", name="uq_activity_dep"),
        CheckConstraint("predecessor_activity_id != successor_activity_id", name="ck_activity_dep_no_self_loop"),
        CheckConstraint("dependency_type IN ('FS')", name="ck_activity_dep_fs_only"),
    )

    id = Column(Integer, primary_key=True, autoincrement=True)
    project_id = Column(Integer, ForeignKey("projects.id", ondelete="CASCADE"), nullable=False, index=True)
    predecessor_activity_id = Column(Integer, ForeignKey("activities.id", ondelete="CASCADE"), nullable=False, index=True)
    successor_activity_id = Column(Integer, ForeignKey("activities.id", ondelete="CASCADE"), nullable=False, index=True)
    dependency_type = Column(String(8), nullable=False, default="FS", server_default="FS")
    lag_working_days = Column(Integer, nullable=False, default=0, server_default="0")
    override_reason = Column(Text, nullable=True)
    created_at = Column(DateTime(timezone=True), nullable=False, default=utc_now)
    updated_at = Column(DateTime(timezone=True), nullable=False, default=utc_now, onupdate=utc_now)

    predecessor = relationship("Activity", foreign_keys=[predecessor_activity_id], back_populates="successor_links")
    successor = relationship("Activity", foreign_keys=[successor_activity_id], back_populates="predecessor_links")


class ActivityBaselineVersion(Base):
    __tablename__ = "activity_baseline_versions"
    __table_args__ = (
        UniqueConstraint("activity_id", "project_baseline_id", name="uq_activity_project_baseline"),
        CheckConstraint("planned_total_quantity >= 0", name="ck_abv_quantity_nonneg"),
        CheckConstraint("budget_amount IS NULL OR budget_amount >= 0", name="ck_abv_budget_nonneg"),
        CheckConstraint("baseline_finish >= baseline_start", name="ck_abv_dates"),
        CheckConstraint("weight >= 0", name="ck_abv_weight_nonneg"),
    )

    id = Column(Integer, primary_key=True, autoincrement=True)
    activity_id = Column(Integer, ForeignKey("activities.id", ondelete="CASCADE"), nullable=False, index=True)
    project_baseline_id = Column(Integer, ForeignKey("project_baselines.id", ondelete="CASCADE"), nullable=False, index=True)
    planned_total_quantity = Column(Numeric(18, 4), nullable=False)
    unit_code = Column(String(32), nullable=False)
    baseline_start = Column(Date, nullable=False)
    baseline_finish = Column(Date, nullable=False)
    budget_amount = Column(Numeric(18, 2), nullable=True)
    weight = Column(Numeric(8, 4), nullable=False, default=Decimal("1.0000"), server_default="1.0000")
    created_at = Column(DateTime(timezone=True), nullable=False, default=utc_now)
    updated_at = Column(DateTime(timezone=True), nullable=False, default=utc_now, onupdate=utc_now)

    activity = relationship("Activity", back_populates="baseline_versions")
    project_baseline = relationship("ProjectBaseline", back_populates="activity_versions")


# ---------------------------------------------------------------------------
# Audit Foundation
# ---------------------------------------------------------------------------

class AuditEvent(Base):
    __tablename__ = "audit_events"
    __table_args__ = (
        Index("ix_audit_events_entity", "entity_type", "entity_id"),
    )

    id = Column(Integer, primary_key=True, autoincrement=True)
    actor_id = Column(Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True, index=True)
    entity_type = Column(String(64), nullable=False)
    entity_id = Column(String(64), nullable=False)
    action = Column(String(64), nullable=False)
    before_json = Column(Text, nullable=True)
    after_json = Column(Text, nullable=True)
    created_at = Column(DateTime(timezone=True), nullable=False, default=utc_now, index=True)


# ---------------------------------------------------------------------------
# Existing History & Ingestion Tables (Preserved Intact)
# ---------------------------------------------------------------------------

class PredictionHistory(Base):
    __tablename__ = "prediction_history"

    id = Column(Integer, primary_key=True, autoincrement=True)
    project_id = Column(Integer, ForeignKey("projects.id"), nullable=False)
    project_baseline_id = Column(Integer, ForeignKey("project_baselines.id", ondelete="SET NULL"), nullable=True, index=True)
    predicted_delay_days = Column(Float, nullable=False)
    risk_category = Column(String, nullable=False)
    confidence = Column(String, nullable=False)
    shap_values_json = Column(Text, nullable=True)
    recommendations_json = Column(Text, nullable=True)
    created_at = Column(DateTime(timezone=True), default=utc_now)

    project = relationship("Project", back_populates="predictions")


class SimulationHistory(Base):
    __tablename__ = "simulation_history"

    id = Column(Integer, primary_key=True, autoincrement=True)
    project_id = Column(Integer, ForeignKey("projects.id"), nullable=False)
    original_delay = Column(Float, nullable=False)
    simulated_delay = Column(Float, nullable=False)
    original_risk = Column(String, nullable=False)
    simulated_risk = Column(String, nullable=False)
    simulation_params_json = Column(Text, nullable=False)
    created_at = Column(DateTime(timezone=True), default=utc_now)

    project = relationship("Project", back_populates="simulations")


class UploadedDataset(Base):
    __tablename__ = "uploaded_datasets"

    id = Column(Integer, primary_key=True, autoincrement=True)
    filename = Column(String, nullable=False)
    total_records = Column(Integer, nullable=False, default=0)
    imported_records = Column(Integer, nullable=False, default=0)
    rejected_records = Column(Integer, nullable=False, default=0)
    status = Column(String, nullable=False, default="Pending")
    created_at = Column(DateTime(timezone=True), default=utc_now)

    records = relationship("ImportedRecord", back_populates="dataset", cascade="all, delete-orphan")


class ImportedRecord(Base):
    __tablename__ = "imported_records"

    id = Column(Integer, primary_key=True, autoincrement=True)
    dataset_id = Column(Integer, ForeignKey("uploaded_datasets.id"), nullable=False)
    project_name = Column(String, nullable=False)
    location = Column(String, nullable=True)
    planned_progress = Column(Float, nullable=True)
    actual_progress = Column(Float, nullable=True)
    workforce_total = Column(Integer, nullable=True)
    workforce_available = Column(Integer, nullable=True)
    equipment_availability = Column(Float, nullable=True)
    material_availability = Column(Float, nullable=True)
    weather_condition = Column(String, nullable=True)
    delay_days = Column(Float, nullable=True)
    imported_at = Column(DateTime(timezone=True), default=utc_now)

    dataset = relationship("UploadedDataset", back_populates="records")


# ---------------------------------------------------------------------------
# Milestone 2: Daily Construction Reporting & Expense Capture
# ---------------------------------------------------------------------------

class DailyReport(Base):
    __tablename__ = "daily_reports"
    __table_args__ = (
        UniqueConstraint("project_id", "report_date", name="uq_daily_report_project_date"),
        CheckConstraint("status IN ('DRAFT', 'SUBMITTED', 'REVIEWED', 'RETURNED')", name="ck_daily_report_status"),
        CheckConstraint("rainfall_mm IS NULL OR rainfall_mm >= 0", name="ck_daily_report_rainfall_nonneg"),
        CheckConstraint(
            "weather_stoppage_hours IS NULL OR (weather_stoppage_hours >= 0 AND weather_stoppage_hours <= 24)",
            name="ck_daily_report_stoppage_range",
        ),
        CheckConstraint("version >= 1", name="ck_daily_report_version_pos"),
        Index("ix_daily_reports_project_date", "project_id", "report_date"),
        Index("ix_daily_reports_status", "status"),
    )

    id = Column(Integer, primary_key=True, autoincrement=True)
    project_id = Column(Integer, ForeignKey("projects.id", ondelete="CASCADE"), nullable=False, index=True)
    report_date = Column(Date, nullable=False)
    submitted_by_user_id = Column(Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True, index=True)
    status = Column(String(32), nullable=False, default="DRAFT", server_default="DRAFT")
    version = Column(Integer, nullable=False, default=1, server_default="1")
    general_remarks = Column(Text, nullable=True)
    no_work_performed = Column(Boolean, nullable=False, default=False, server_default=sa_false())
    no_work_reason = Column(Text, nullable=True)
    weather_condition = Column(String(64), nullable=True)
    rainfall_mm = Column(Numeric(8, 2), nullable=True)
    weather_stoppage_hours = Column(Numeric(6, 2), nullable=True)
    submitted_at = Column(DateTime(timezone=True), nullable=True)
    reviewed_by_user_id = Column(Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    reviewed_at = Column(DateTime(timezone=True), nullable=True)
    review_note = Column(Text, nullable=True)
    created_at = Column(DateTime(timezone=True), nullable=False, default=utc_now)
    updated_at = Column(DateTime(timezone=True), nullable=False, default=utc_now, onupdate=utc_now)

    project = relationship("Project", back_populates="daily_reports")
    submitted_by = relationship("User", foreign_keys=[submitted_by_user_id])
    reviewed_by = relationship("User", foreign_keys=[reviewed_by_user_id])
    activity_progress = relationship(
        "DailyActivityProgress", back_populates="daily_report", cascade="all, delete-orphan"
    )
    workforce_observation = relationship(
        "WorkforceObservation", back_populates="daily_report", uselist=False, cascade="all, delete-orphan"
    )
    equipment_observations = relationship(
        "EquipmentObservation", back_populates="daily_report", cascade="all, delete-orphan"
    )
    material_observations = relationship(
        "MaterialObservation", back_populates="daily_report", cascade="all, delete-orphan"
    )
    delay_events = relationship("DelayEvent", back_populates="daily_report", cascade="all, delete-orphan")
    expense_entries = relationship("ExpenseEntry", back_populates="daily_report", cascade="all, delete-orphan")


class DailyActivityProgress(Base):
    __tablename__ = "daily_activity_progress"
    __table_args__ = (
        UniqueConstraint("daily_report_id", "activity_id", name="uq_daily_activity_once_per_report"),
        CheckConstraint("completed_quantity_today >= 0", name="ck_dap_qty_nonneg"),
        CheckConstraint("work_hours IS NULL OR (work_hours >= 0 AND work_hours <= 24)", name="ck_dap_hours_range"),
    )

    id = Column(Integer, primary_key=True, autoincrement=True)
    daily_report_id = Column(Integer, ForeignKey("daily_reports.id", ondelete="CASCADE"), nullable=False, index=True)
    activity_id = Column(Integer, ForeignKey("activities.id", ondelete="CASCADE"), nullable=False, index=True)
    completed_quantity_today = Column(Numeric(18, 4), nullable=False)
    unit_code_snapshot = Column(String(32), nullable=False)
    work_hours = Column(Numeric(6, 2), nullable=True)
    remarks = Column(Text, nullable=True)
    created_at = Column(DateTime(timezone=True), nullable=False, default=utc_now)
    updated_at = Column(DateTime(timezone=True), nullable=False, default=utc_now, onupdate=utc_now)

    daily_report = relationship("DailyReport", back_populates="activity_progress")
    activity = relationship("Activity")


class WorkforceObservation(Base):
    __tablename__ = "workforce_observations"
    __table_args__ = (
        CheckConstraint("workers_present >= 0", name="ck_wo_workers_nonneg"),
        CheckConstraint(
            "skilled_workers_present IS NULL OR skilled_workers_present >= 0", name="ck_wo_skilled_nonneg"
        ),
        CheckConstraint(
            "unskilled_workers_present IS NULL OR unskilled_workers_present >= 0", name="ck_wo_unskilled_nonneg"
        ),
        CheckConstraint("actual_work_hours IS NULL OR actual_work_hours >= 0", name="ck_wo_hours_nonneg"),
        CheckConstraint("overtime_hours IS NULL OR overtime_hours >= 0", name="ck_wo_overtime_nonneg"),
    )

    id = Column(Integer, primary_key=True, autoincrement=True)
    daily_report_id = Column(
        Integer, ForeignKey("daily_reports.id", ondelete="CASCADE"), nullable=False, unique=True, index=True
    )
    workers_present = Column(Integer, nullable=False, default=0)
    skilled_workers_present = Column(Integer, nullable=True)
    unskilled_workers_present = Column(Integer, nullable=True)
    actual_work_hours = Column(Numeric(8, 2), nullable=True)
    overtime_hours = Column(Numeric(8, 2), nullable=True)
    remarks = Column(Text, nullable=True)

    daily_report = relationship("DailyReport", back_populates="workforce_observation")


class EquipmentObservation(Base):
    __tablename__ = "equipment_observations"
    __table_args__ = (
        CheckConstraint("required_count IS NULL OR required_count >= 0", name="ck_eo_req_nonneg"),
        CheckConstraint("available_count >= 0", name="ck_eo_avail_nonneg"),
        CheckConstraint("operating_hours IS NULL OR (operating_hours >= 0 AND operating_hours <= 24)", name="ck_eo_op_hrs"),
        CheckConstraint("downtime_hours IS NULL OR (downtime_hours >= 0 AND downtime_hours <= 24)", name="ck_eo_dt_hrs"),
        CheckConstraint("breakdown_count >= 0", name="ck_eo_breakdown_nonneg"),
    )

    id = Column(Integer, primary_key=True, autoincrement=True)
    daily_report_id = Column(Integer, ForeignKey("daily_reports.id", ondelete="CASCADE"), nullable=False, index=True)
    equipment_type = Column(String(150), nullable=False)
    required_count = Column(Integer, nullable=True)
    available_count = Column(Integer, nullable=False, default=0)
    operating_hours = Column(Numeric(8, 2), nullable=True)
    downtime_hours = Column(Numeric(8, 2), nullable=True)
    breakdown_count = Column(Integer, nullable=False, default=0)
    remarks = Column(Text, nullable=True)

    daily_report = relationship("DailyReport", back_populates="equipment_observations")


class MaterialObservation(Base):
    __tablename__ = "material_observations"
    __table_args__ = (
        CheckConstraint("quantity_received >= 0", name="ck_mo_rec_nonneg"),
        CheckConstraint("quantity_consumed >= 0", name="ck_mo_cons_nonneg"),
        CheckConstraint("closing_stock IS NULL OR closing_stock >= 0", name="ck_mo_stock_nonneg"),
        CheckConstraint(
            "availability_status IN ('SUFFICIENT', 'LOW', 'SHORTAGE')",
            name="ck_mo_avail_status",
        ),
    )

    id = Column(Integer, primary_key=True, autoincrement=True)
    daily_report_id = Column(Integer, ForeignKey("daily_reports.id", ondelete="CASCADE"), nullable=False, index=True)
    material_name = Column(String(150), nullable=False)
    quantity_received = Column(Numeric(18, 4), nullable=False, default=Decimal("0"))
    quantity_consumed = Column(Numeric(18, 4), nullable=False, default=Decimal("0"))
    closing_stock = Column(Numeric(18, 4), nullable=True)
    unit_code = Column(String(32), nullable=False)
    availability_status = Column(String(32), nullable=False, default="SUFFICIENT", server_default="SUFFICIENT")
    remarks = Column(Text, nullable=True)

    daily_report = relationship("DailyReport", back_populates="material_observations")


class DelayEvent(Base):
    __tablename__ = "delay_events"
    __table_args__ = (
        CheckConstraint(
            "category IN ('WORKFORCE_SHORTAGE', 'EQUIPMENT_BREAKDOWN', 'MATERIAL_SHORTAGE', "
            "'WEATHER', 'DESIGN_CHANGE', 'APPROVAL_DELAY', 'SITE_ACCESS', 'REWORK', 'OTHER')",
            name="ck_delay_event_category",
        ),
        CheckConstraint("duration_hours > 0 AND duration_hours <= 24", name="ck_delay_event_duration_pos"),
    )

    id = Column(Integer, primary_key=True, autoincrement=True)
    daily_report_id = Column(Integer, ForeignKey("daily_reports.id", ondelete="CASCADE"), nullable=False, index=True)
    activity_id = Column(Integer, ForeignKey("activities.id", ondelete="SET NULL"), nullable=True, index=True)
    category = Column(String(64), nullable=False)
    description = Column(Text, nullable=False)
    duration_hours = Column(Numeric(6, 2), nullable=False)
    start_time = Column(Time, nullable=True)
    end_time = Column(Time, nullable=True)
    resolved = Column(Boolean, nullable=False, default=False, server_default=sa_false())
    created_at = Column(DateTime(timezone=True), nullable=False, default=utc_now)

    daily_report = relationship("DailyReport", back_populates="delay_events")
    activity = relationship("Activity")


class ExpenseEntry(Base):
    __tablename__ = "expense_entries"
    __table_args__ = (
        CheckConstraint(
            "expense_category IN ('LABOUR', 'MATERIALS', 'EQUIPMENT', 'SUBCONTRACTOR', 'TRANSPORTATION', 'OTHER')",
            name="ck_expense_category",
        ),
        CheckConstraint("amount > 0", name="ck_expense_amount_pos"),
    )

    id = Column(Integer, primary_key=True, autoincrement=True)
    daily_report_id = Column(Integer, ForeignKey("daily_reports.id", ondelete="CASCADE"), nullable=False, index=True)
    activity_id = Column(Integer, ForeignKey("activities.id", ondelete="SET NULL"), nullable=True, index=True)
    expense_category = Column(String(64), nullable=False)
    description = Column(Text, nullable=False)
    amount = Column(Numeric(18, 2), nullable=False)
    currency_code = Column(String(3), nullable=False)
    vendor_name = Column(String(200), nullable=True)
    reference_number = Column(String(100), nullable=True)
    expense_date = Column(Date, nullable=False)
    created_at = Column(DateTime(timezone=True), nullable=False, default=utc_now)

    daily_report = relationship("DailyReport", back_populates="expense_entries")
    activity = relationship("Activity")
