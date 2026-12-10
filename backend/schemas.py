"""Pydantic v2 schemas for SiteSense API."""
from datetime import datetime
from typing import List, Optional, Any
from pydantic import BaseModel, Field, ConfigDict


# ---------------------------------------------------------------------------
# Project schemas
# ---------------------------------------------------------------------------

class ProjectCreate(BaseModel):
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
    name: Optional[str] = None
    location: Optional[str] = None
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
    budget: Optional[float] = Field(default=None, gt=0)
    status: Optional[str] = None
    risk_level: Optional[str] = None


class ProjectResponse(ProjectCreate):
    id: int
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
