"""Pydantic v2 schemas for SiteSense API."""
from datetime import date, datetime, time
from decimal import Decimal
from typing import List, Optional, Literal
from pydantic import BaseModel, Field, ConfigDict


# ---------------------------------------------------------------------------
# Auth & Identity schemas
# ---------------------------------------------------------------------------

class LoginRequest(BaseModel):
    email: str = Field(min_length=3, max_length=255)
    password: str = Field(min_length=1, max_length=255)


class AuthUserResponse(BaseModel):
    id: int
    organization_id: Optional[int] = None
    full_name: str
    email: str
    role: Literal["ADMIN", "PROJECT_MANAGER"]
    is_active: bool
    assigned_project_ids: List[int] = []
    created_at: datetime
    updated_at: datetime
    model_config = ConfigDict(from_attributes=True)


class AdminUserCreate(BaseModel):
    full_name: str = Field(min_length=1, max_length=200)
    email: str = Field(min_length=3, max_length=255)
    password: str = Field(min_length=8, max_length=255)
    role: Literal["ADMIN", "PROJECT_MANAGER"] = "PROJECT_MANAGER"


class AdminUserUpdate(BaseModel):
    full_name: Optional[str] = Field(default=None, min_length=1, max_length=200)
    role: Optional[Literal["ADMIN", "PROJECT_MANAGER"]] = None
    is_active: Optional[bool] = None


class AdminUserResponse(BaseModel):
    id: int
    organization_id: Optional[int] = None
    full_name: str
    email: str
    role: Literal["ADMIN", "PROJECT_MANAGER"]
    is_active: bool
    created_at: datetime
    updated_at: datetime
    model_config = ConfigDict(from_attributes=True)


class ProjectAssignmentCreate(BaseModel):
    user_id: int = Field(gt=0)
    assignment_role: Literal["PROJECT_MANAGER", "ADMIN", "VIEWER"] = "PROJECT_MANAGER"


class ProjectAssignmentResponse(BaseModel):
    id: int
    project_id: int
    user_id: int
    user_full_name: str
    user_email: str
    user_role: str
    assignment_role: str
    assigned_at: datetime
    ended_at: Optional[datetime] = None
    is_active: bool


# ---------------------------------------------------------------------------
# Project schemas
# ---------------------------------------------------------------------------

class ProjectCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    name: str
    location: str
    project_manager: str
    planned_start: str
    planned_completion: str
    actual_progress: float = Field(ge=0, le=100)
    planned_progress: float = Field(ge=0, le=100)
    total_workforce: int = Field(gt=0)
    available_workforce: int = Field(ge=0)
    equipment_availability: float = Field(ge=0, le=100)
    material_availability: float = Field(ge=0, le=100)
    weather_condition: str  # Good/Fair/Poor
    budget: float = Field(gt=0)
    status: str  # Active/At Risk/Completed/On Hold
    risk_level: str = "Medium"  # Low/Medium/High


class ProjectUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    name: Optional[str] = None
    project_code: Optional[str] = None
    project_type: Optional[str] = None
    location: Optional[str] = None
    description: Optional[str] = None
    site_address: Optional[str] = None
    reference_number: Optional[str] = None
    project_manager: Optional[str] = None
    planned_start: Optional[str] = None
    planned_completion: Optional[str] = None
    actual_progress: Optional[float] = Field(default=None, ge=0, le=100)
    planned_progress: Optional[float] = Field(default=None, ge=0, le=100)
    total_workforce: Optional[int] = Field(default=None, gt=0)
    available_workforce: Optional[int] = Field(default=None, ge=0)
    equipment_availability: Optional[float] = Field(default=None, ge=0, le=100)
    material_availability: Optional[float] = Field(default=None, ge=0, le=100)
    weather_condition: Optional[str] = None
    budget: Optional[float] = Field(default=None, ge=0)
    approved_budget_amount: Optional[float] = Field(default=None, ge=0)
    currency_code: Optional[str] = None
    timezone: Optional[str] = None
    working_calendar_id: Optional[int] = None
    status: Optional[str] = None
    lifecycle_status: Optional[str] = None
    risk_level: Optional[str] = None


class ProjectResponse(BaseModel):
    id: int
    organization_id: Optional[int] = None
    working_calendar_id: Optional[int] = None
    project_code: Optional[str] = None
    project_type: Optional[str] = None
    description: Optional[str] = None
    site_address: Optional[str] = None
    reference_number: Optional[str] = None
    name: str
    location: str
    project_manager: str
    planned_start: str
    planned_completion: str
    actual_progress: float
    planned_progress: float
    total_workforce: int
    available_workforce: int
    equipment_availability: float
    material_availability: float
    weather_condition: str
    budget: float
    approved_budget_amount: Optional[float] = None
    currency_code: str = "INR"
    timezone: str = "Asia/Kolkata"
    status: str
    lifecycle_status: str = "Active"
    risk_level: str
    has_genuine_risk: bool = False
    assigned_pm_names: List[str] = []
    created_at: datetime
    updated_at: datetime
    model_config = ConfigDict(from_attributes=True)


# ---------------------------------------------------------------------------
# Prediction schemas
# ---------------------------------------------------------------------------

class PredictionRequest(BaseModel):
    project_id: Optional[int] = None
    # For inline predictions without a saved project:
    planned_progress: Optional[float] = None
    actual_progress: Optional[float] = None
    total_workforce: Optional[int] = None
    available_workforce: Optional[int] = None
    equipment_availability: Optional[float] = None
    material_availability: Optional[float] = None
    weather_condition: Optional[str] = None
    planned_start: Optional[str] = None
    planned_completion: Optional[str] = None


class PredictionResponse(BaseModel):
    project_id: Optional[int]
    project_name: Optional[str]
    predicted_delay_days: float
    risk_category: str
    confidence: str
    recommendations: List[str]
    feature_importance: Optional[dict]
    created_at: datetime


class PredictionHistoryResponse(BaseModel):
    id: int
    project_id: int
    project_name: Optional[str] = None
    predicted_delay_days: float
    risk_category: str
    confidence: str
    created_at: datetime
    model_config = ConfigDict(from_attributes=True)


# ---------------------------------------------------------------------------
# Simulation schemas
# ---------------------------------------------------------------------------

class SimulationRequest(BaseModel):
    project_id: int
    workforce_availability: float = Field(ge=0, le=100)
    equipment_availability: float = Field(ge=0, le=100)
    material_availability: float = Field(ge=0, le=100)


class SimulationResponse(BaseModel):
    project_id: int
    project_name: str
    original_delay: float
    simulated_delay: float
    delay_change: float
    delay_change_pct: float
    original_risk: str
    simulated_risk: str
    recommendations: List[str]


# ---------------------------------------------------------------------------
# Dashboard schemas
# ---------------------------------------------------------------------------

class DashboardStats(BaseModel):
    total_projects: int
    active_projects: int
    at_risk_projects: int
    completed_projects: int
    on_hold_projects: int
    avg_predicted_delay: float
    avg_actual_progress: float
    avg_planned_progress: float
    risk_distribution: dict
    status_distribution: dict


# ---------------------------------------------------------------------------
# Ingestion schemas
# ---------------------------------------------------------------------------

class UploadPreview(BaseModel):
    upload_id: str
    filename: str
    row_count: int
    columns: List[str]
    preview: List[dict]
    null_counts: dict
    suggested_mappings: dict


class ColumnMappingRequest(BaseModel):
    upload_id: Optional[str] = None
    temp_file_id: Optional[str] = None
    mappings: Optional[dict] = None  # {uploaded_col: internal_field or "ignore"} or inverted
    column_mappings: Optional[dict] = None

    def get_upload_id(self) -> str:
        return self.upload_id or self.temp_file_id or ""

    def get_mappings(self) -> dict:
        return self.mappings if self.mappings is not None else (self.column_mappings or {})


class ImportRequest(BaseModel):
    upload_id: Optional[str] = None
    temp_file_id: Optional[str] = None
    mappings: Optional[dict] = None
    column_mappings: Optional[dict] = None

    def get_upload_id(self) -> str:
        return self.upload_id or self.temp_file_id or ""

    def get_mappings(self) -> dict:
        return self.mappings if self.mappings is not None else (self.column_mappings or {})


class ImportResponse(BaseModel):
    dataset_id: int
    total_records: int
    imported_records: int
    rejected_records: int
    errors: List[str]


# ---------------------------------------------------------------------------
# Training schemas
# ---------------------------------------------------------------------------

class TrainingMetrics(BaseModel):
    r2: float
    mae: float
    rmse: float
    samples: int
    message: str


# ---------------------------------------------------------------------------
# Milestone 1.3: Working Calendars, Baselines, Activities & Setup Schemas
# ---------------------------------------------------------------------------

class WorkingCalendarCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    name: str = Field(min_length=1, max_length=150)
    timezone: str = Field(default="Asia/Kolkata", min_length=1, max_length=64)
    working_weekdays: Optional[List[int]] = None
    weekend_days: Optional[List[int]] = None
    work_hours_per_day: float = Field(default=8.0, gt=0, le=24)
    holidays: List[str] = []
    is_default: bool = False


class WorkingCalendarUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    name: Optional[str] = Field(default=None, min_length=1, max_length=150)
    timezone: Optional[str] = Field(default=None, min_length=1, max_length=64)
    working_weekdays: Optional[List[int]] = None
    weekend_days: Optional[List[int]] = None
    work_hours_per_day: Optional[float] = Field(default=None, gt=0, le=24)
    holidays: Optional[List[str]] = None
    is_default: Optional[bool] = None


class WorkingCalendarResponse(BaseModel):
    id: int
    organization_id: Optional[int] = None
    name: str
    timezone: str
    workdays_per_week: int
    work_hours_per_day: float
    working_weekdays: List[int]
    weekend_days: List[int]
    holidays: List[str]
    is_default: bool
    created_at: datetime
    updated_at: datetime


class ActivityCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    client_key: Optional[str] = None
    parent_activity_id: Optional[int] = None
    parent_activity_code: Optional[str] = None
    activity_code: Optional[str] = Field(default=None, max_length=64)
    name: str = Field(min_length=1, max_length=255)
    description: Optional[str] = None
    block_zone: Optional[str] = Field(default=None, max_length=100)
    floor_label: Optional[str] = Field(default=None, max_length=100)
    zone_label: Optional[str] = Field(default=None, max_length=100)
    activity_type: str = Field(default="CONSTRUCTION", max_length=64)
    planned_total_quantity: float = Field(ge=0)
    unit_code: str = Field(min_length=1, max_length=32)
    budget_amount: Optional[float] = Field(default=None, ge=0)
    baseline_start: date
    baseline_finish: date
    sort_order: Optional[int] = Field(default=None, ge=0)
    status: str = Field(default="Planned", max_length=32)
    is_milestone: bool = False


class ActivityUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    parent_activity_id: Optional[int] = None
    activity_code: Optional[str] = Field(default=None, max_length=64)
    name: Optional[str] = Field(default=None, min_length=1, max_length=255)
    description: Optional[str] = None
    block_zone: Optional[str] = Field(default=None, max_length=100)
    floor_label: Optional[str] = Field(default=None, max_length=100)
    zone_label: Optional[str] = Field(default=None, max_length=100)
    activity_type: Optional[str] = Field(default=None, max_length=64)
    planned_total_quantity: Optional[float] = Field(default=None, ge=0)
    unit_code: Optional[str] = Field(default=None, min_length=1, max_length=32)
    budget_amount: Optional[float] = Field(default=None, ge=0)
    baseline_start: Optional[date] = None
    baseline_finish: Optional[date] = None
    sort_order: Optional[int] = Field(default=None, ge=0)
    status: Optional[str] = Field(default=None, max_length=32)
    is_milestone: Optional[bool] = None


class ActivityResponse(BaseModel):
    id: int
    project_id: int
    parent_activity_id: Optional[int] = None
    activity_code: str
    name: str
    description: Optional[str] = None
    block_zone: Optional[str] = None
    floor_label: Optional[str] = None
    zone_label: Optional[str] = None
    activity_type: str
    tracking_method: str
    planned_total_quantity: float
    unit_code: str
    budget_amount: Optional[float] = None
    currency_code: Optional[str] = None
    baseline_start: date
    baseline_finish: date
    planned_working_days: int
    sort_order: int
    status: str
    is_milestone: bool
    is_active: bool
    created_at: datetime
    updated_at: datetime


class DependencySetupItem(BaseModel):
    model_config = ConfigDict(extra="forbid")

    predecessor_key: str
    successor_key: str
    dependency_type: Literal["FS"] = "FS"
    lag_working_days: int = Field(default=0, ge=0)
    override_reason: Optional[str] = None


class ActivityDependencyCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    predecessor_activity_id: int = Field(gt=0)
    successor_activity_id: int = Field(gt=0)
    dependency_type: str = Field(default="FS", max_length=8)
    lag_working_days: int = Field(default=0, ge=0)
    override_reason: Optional[str] = None


class ActivityDependencyResponse(BaseModel):
    id: int
    project_id: int
    predecessor_activity_id: int
    predecessor_code: str
    predecessor_name: str
    successor_activity_id: int
    successor_code: str
    successor_name: str
    dependency_type: str
    lag_working_days: int
    override_reason: Optional[str] = None
    date_warning: Optional[str] = None


class ProjectBaselineRevisionCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    planned_start_date: date
    planned_completion_date: date
    budget_amount: float = Field(ge=0)
    currency_code: str = Field(min_length=3, max_length=3)
    working_calendar_id: Optional[int] = None
    reason: str = Field(min_length=3, max_length=1000)


class ProjectBaselineResponse(BaseModel):
    id: int
    project_id: int
    working_calendar_id: Optional[int] = None
    working_calendar_name: Optional[str] = None
    version: int
    effective_from: date
    approved_at: Optional[datetime] = None
    approved_by: Optional[int] = None
    approved_by_name: Optional[str] = None
    approval_status: str
    reason: Optional[str] = None
    planned_start_date: date
    planned_completion_date: date
    planned_working_days: int
    budget_amount: float
    currency_code: str
    is_current: bool
    created_at: datetime


class ProjectSetupCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    name: str = Field(min_length=1, max_length=255)
    project_code: str = Field(min_length=1, max_length=64)
    project_type: str = Field(default="Commercial", max_length=64)
    location: str = Field(min_length=1, max_length=255)
    description: Optional[str] = None
    site_address: Optional[str] = Field(default=None, max_length=255)
    reference_number: Optional[str] = Field(default=None, max_length=100)
    currency_code: str = Field(default="INR", min_length=3, max_length=3)
    timezone: str = Field(default="Asia/Kolkata", min_length=1, max_length=64)
    approved_budget_amount: float = Field(ge=0)
    planned_start: date
    planned_completion: date
    working_calendar_id: Optional[int] = None
    lifecycle_status: str = Field(default="Planning", max_length=32)
    project_manager_user_id: Optional[int] = None
    baseline_reason: Optional[str] = "Initial approved project baseline"
    activities: List[ActivityCreate] = []
    dependencies: List[DependencySetupItem] = []


class BudgetAllocationSummary(BaseModel):
    approved_budget: float
    allocated_budget: float
    unallocated_budget: float
    exceeds_budget: bool


class ActivityListResponse(BaseModel):
    project_id: int
    currency_code: str
    budget_summary: BudgetAllocationSummary
    activities: List[ActivityResponse]
    dependencies: List[ActivityDependencyResponse]


class ProjectSetupResult(BaseModel):
    project: ProjectResponse
    current_baseline: ProjectBaselineResponse
    budget_summary: BudgetAllocationSummary
    schedule_warnings: List[str] = []


class ProjectScheduleOverviewResponse(BaseModel):
    project: ProjectResponse
    working_calendar: Optional[WorkingCalendarResponse] = None
    current_baseline: Optional[ProjectBaselineResponse] = None
    baselines: List[ProjectBaselineResponse] = []
    activities: List[ActivityResponse] = []
    dependencies: List[ActivityDependencyResponse] = []
    budget_summary: BudgetAllocationSummary
    schedule_warnings: List[str] = []
    assigned_managers: List[ProjectAssignmentResponse] = []


# ---------------------------------------------------------------------------
# Milestone 2: Daily Construction Reporting & Expense Schemas
# ---------------------------------------------------------------------------

class DailyActivityProgressInput(BaseModel):
    model_config = ConfigDict(extra="forbid")

    activity_id: int = Field(gt=0)
    completed_quantity_today: float = Field(ge=0)
    unit_code: Optional[str] = Field(default=None, max_length=32)
    work_hours: Optional[float] = Field(default=None, ge=0, le=24)
    remarks: Optional[str] = None


class DailyActivityProgressResponse(BaseModel):
    id: int
    activity_id: int
    activity_code: str
    activity_name: str
    block_zone: Optional[str] = None
    floor_label: Optional[str] = None
    zone_label: Optional[str] = None
    planned_total_quantity: float
    completed_quantity_today: float
    unit_code_snapshot: str
    work_hours: Optional[float] = None
    remarks: Optional[str] = None


class WorkforceObservationInput(BaseModel):
    model_config = ConfigDict(extra="forbid")

    workers_present: int = Field(ge=0)
    skilled_workers_present: Optional[int] = Field(default=None, ge=0)
    unskilled_workers_present: Optional[int] = Field(default=None, ge=0)
    actual_work_hours: Optional[float] = Field(default=None, ge=0)
    overtime_hours: Optional[float] = Field(default=None, ge=0)
    remarks: Optional[str] = None


class WorkforceObservationResponse(BaseModel):
    id: int
    workers_present: int
    skilled_workers_present: Optional[int] = None
    unskilled_workers_present: Optional[int] = None
    actual_work_hours: Optional[float] = None
    overtime_hours: Optional[float] = None
    remarks: Optional[str] = None


class EquipmentObservationInput(BaseModel):
    model_config = ConfigDict(extra="forbid")

    equipment_type: str = Field(min_length=1, max_length=150)
    required_count: Optional[int] = Field(default=None, ge=0)
    available_count: int = Field(ge=0)
    operating_hours: Optional[float] = Field(default=None, ge=0, le=24)
    downtime_hours: Optional[float] = Field(default=None, ge=0, le=24)
    breakdown_count: int = Field(default=0, ge=0)
    remarks: Optional[str] = None


class EquipmentObservationResponse(BaseModel):
    id: int
    equipment_type: str
    required_count: Optional[int] = None
    available_count: int
    operating_hours: Optional[float] = None
    downtime_hours: Optional[float] = None
    breakdown_count: int
    remarks: Optional[str] = None


class MaterialObservationInput(BaseModel):
    model_config = ConfigDict(extra="forbid")

    material_name: str = Field(min_length=1, max_length=150)
    quantity_received: float = Field(default=0, ge=0)
    quantity_consumed: float = Field(default=0, ge=0)
    closing_stock: Optional[float] = Field(default=None, ge=0)
    unit_code: str = Field(min_length=1, max_length=32)
    availability_status: str = Field(default="SUFFICIENT", max_length=32)
    remarks: Optional[str] = None


class MaterialObservationResponse(BaseModel):
    id: int
    material_name: str
    quantity_received: float
    quantity_consumed: float
    closing_stock: Optional[float] = None
    unit_code: str
    availability_status: str
    remarks: Optional[str] = None


class DelayEventInput(BaseModel):
    model_config = ConfigDict(extra="forbid")

    activity_id: Optional[int] = Field(default=None, gt=0)
    category: str = Field(min_length=1, max_length=64)
    description: str = Field(min_length=1)
    duration_hours: float = Field(gt=0, le=24)
    start_time: Optional[time] = None
    end_time: Optional[time] = None
    resolved: bool = False


class DelayEventResponse(BaseModel):
    id: int
    activity_id: Optional[int] = None
    activity_code: Optional[str] = None
    activity_name: Optional[str] = None
    category: str
    description: str
    duration_hours: float
    start_time: Optional[time] = None
    end_time: Optional[time] = None
    resolved: bool
    created_at: datetime


class ExpenseEntryInput(BaseModel):
    model_config = ConfigDict(extra="forbid")

    activity_id: Optional[int] = Field(default=None, gt=0)
    expense_category: str = Field(min_length=1, max_length=64)
    description: str = Field(min_length=1)
    amount: Decimal = Field(gt=0)
    currency_code: Optional[str] = Field(default=None, min_length=3, max_length=3)
    vendor_name: Optional[str] = Field(default=None, max_length=200)
    reference_number: Optional[str] = Field(default=None, max_length=100)
    expense_date: Optional[date] = None


class ExpenseEntryResponse(BaseModel):
    id: int
    activity_id: Optional[int] = None
    activity_code: Optional[str] = None
    activity_name: Optional[str] = None
    expense_category: str
    description: str
    amount: float
    amount_decimal: str
    currency_code: str
    vendor_name: Optional[str] = None
    reference_number: Optional[str] = None
    expense_date: date
    created_at: datetime


class DailyReportCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    project_id: int = Field(gt=0)
    report_date: date
    general_remarks: Optional[str] = None
    no_work_performed: bool = False
    no_work_reason: Optional[str] = None
    weather_condition: Optional[str] = Field(default=None, max_length=64)
    rainfall_mm: Optional[float] = Field(default=None, ge=0)
    weather_stoppage_hours: Optional[float] = Field(default=None, ge=0, le=24)
    submit_now: bool = False
    activity_progress: List[DailyActivityProgressInput] = []
    workforce_observation: Optional[WorkforceObservationInput] = None
    equipment_observations: List[EquipmentObservationInput] = []
    material_observations: List[MaterialObservationInput] = []
    delay_events: List[DelayEventInput] = []
    expense_entries: List[ExpenseEntryInput] = []


class DailyReportUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    expected_version: Optional[int] = Field(default=None, ge=1)
    general_remarks: Optional[str] = None
    no_work_performed: bool = False
    no_work_reason: Optional[str] = None
    weather_condition: Optional[str] = Field(default=None, max_length=64)
    rainfall_mm: Optional[float] = Field(default=None, ge=0)
    weather_stoppage_hours: Optional[float] = Field(default=None, ge=0, le=24)
    activity_progress: List[DailyActivityProgressInput] = []
    workforce_observation: Optional[WorkforceObservationInput] = None
    equipment_observations: List[EquipmentObservationInput] = []
    material_observations: List[MaterialObservationInput] = []
    delay_events: List[DelayEventInput] = []
    expense_entries: List[ExpenseEntryInput] = []


class DailyReportSummaryResponse(BaseModel):
    id: int
    project_id: int
    project_name: str
    project_code: Optional[str] = None
    currency_code: str
    report_date: date
    submitted_by_user_id: Optional[int] = None
    submitted_by_name: Optional[str] = None
    status: str
    version: int
    no_work_performed: bool
    activity_count: int
    interruption_count: int
    expense_count: int
    daily_expense_total: float
    daily_expense_total_decimal: str
    review_note: Optional[str] = None
    submitted_at: Optional[datetime] = None
    reviewed_at: Optional[datetime] = None
    updated_at: datetime


class DailyReportDetailResponse(DailyReportSummaryResponse):
    general_remarks: Optional[str] = None
    no_work_reason: Optional[str] = None
    weather_condition: Optional[str] = None
    rainfall_mm: Optional[float] = None
    weather_stoppage_hours: Optional[float] = None
    reviewed_by_user_id: Optional[int] = None
    reviewed_by_name: Optional[str] = None
    created_at: datetime
    activity_progress: List[DailyActivityProgressResponse] = []
    workforce_observation: Optional[WorkforceObservationResponse] = None
    equipment_observations: List[EquipmentObservationResponse] = []
    material_observations: List[MaterialObservationResponse] = []
    delay_events: List[DelayEventResponse] = []
    expense_entries: List[ExpenseEntryResponse] = []


class DailyReportReviewRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    review_note: Optional[str] = Field(default=None, max_length=2000)


class DailyReportReturnRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    review_note: str = Field(min_length=3, max_length=2000)
