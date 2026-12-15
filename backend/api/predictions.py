"""
Prediction inference, history tracking, and on-demand model training router.
Protected with RBAC: Admin has org-wide access and `/train`; PMs can access assigned projects only.
"""
import json
from datetime import datetime, timezone
from typing import List
from fastapi import APIRouter, Depends, HTTPException, Request
from sqlalchemy.orm import Session
from sqlalchemy import desc
from backend.database import get_db
from backend.dependencies import get_current_user, require_admin, verify_project_access
from backend.models_db import Project, ProjectAssignment, ProjectBaseline, PredictionHistory, User
from backend.schemas import (
    PredictionRequest,
    PredictionResponse,
    PredictionHistoryResponse,
    TrainingMetrics,
)
from backend.ml.trainer import ProjectModelTrainer

router = APIRouter(tags=["Predictions"])


@router.post("/predict", response_model=PredictionResponse)
def predict(
    request: PredictionRequest,
    fastapi_req: Request,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Run delay and risk prediction on an authorized project or ad-hoc inline parameters."""
    predictor = getattr(fastapi_req.app.state, "predictor", None)
    if not predictor:
        from backend.ml.predictor import ProjectPredictor
        predictor = ProjectPredictor()
        predictor.load_models()

    project_name = None
    project_dict = {}

    if request.project_id:
        project = verify_project_access(db, request.project_id, current_user)
        project_name = project.name
        project_dict = {
            "name": project.name,
            "planned_progress": project.planned_progress,
            "actual_progress": project.actual_progress,
            "total_workforce": project.total_workforce,
            "available_workforce": project.available_workforce,
            "equipment_availability": project.equipment_availability,
            "material_availability": project.material_availability,
            "weather_condition": project.weather_condition,
            "planned_start": project.planned_start,
            "planned_completion": project.planned_completion,
        }
    else:
        project_name = "Ad-hoc Inline Project"
        project_dict = {
            "name": project_name,
            "planned_progress": request.planned_progress if request.planned_progress is not None else 50.0,
            "actual_progress": request.actual_progress if request.actual_progress is not None else 45.0,
            "total_workforce": request.total_workforce if request.total_workforce is not None else 100,
            "available_workforce": request.available_workforce if request.available_workforce is not None else 85,
            "equipment_availability": request.equipment_availability if request.equipment_availability is not None else 80.0,
            "material_availability": request.material_availability if request.material_availability is not None else 80.0,
            "weather_condition": request.weather_condition or "Fair",
            "planned_start": request.planned_start or "2024-01-01",
            "planned_completion": request.planned_completion or "2024-12-31",
        }

    delay, risk, confidence, recs = predictor.predict(project_dict)
    explanation = predictor.explain(project_dict)
    now = datetime.now(timezone.utc)

    if request.project_id:
        current_baseline = (
            db.query(ProjectBaseline.id)
            .filter(ProjectBaseline.project_id == request.project_id, ProjectBaseline.is_current.is_(True))
            .first()
        )
        history_entry = PredictionHistory(
            project_id=request.project_id,
            project_baseline_id=current_baseline[0] if current_baseline else None,
            predicted_delay_days=delay,
            risk_category=risk,
            confidence=confidence,
            shap_values_json=json.dumps(explanation.get("feature_importance", {})),
            recommendations_json=json.dumps(recs),
            created_at=now,
        )
        db.add(history_entry)
        db.commit()

    return PredictionResponse(
        project_id=request.project_id,
        project_name=project_name,
        predicted_delay_days=delay,
        risk_category=risk,
        confidence=confidence,
        recommendations=recs,
        feature_importance=explanation.get("feature_importance", {}),
        created_at=now,
    )


@router.get("/history", response_model=List[PredictionHistoryResponse])
def get_history(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Retrieve prediction audit trail scoped to authorized projects."""
    query = (
        db.query(PredictionHistory, Project.name.label("project_name"))
        .join(Project, PredictionHistory.project_id == Project.id)
        .filter(Project.organization_id == current_user.organization_id)
    )
    if current_user.role != "ADMIN":
        query = query.join(
            ProjectAssignment,
            (ProjectAssignment.project_id == Project.id)
            & (ProjectAssignment.user_id == current_user.id)
            & (ProjectAssignment.is_active.is_(True)),
        )

    records = query.order_by(desc(PredictionHistory.created_at)).all()
    return [
        PredictionHistoryResponse(
            id=pred.id,
            project_id=pred.project_id,
            project_name=proj_name,
            predicted_delay_days=pred.predicted_delay_days,
            risk_category=pred.risk_category,
            confidence=pred.confidence,
            created_at=pred.created_at,
        )
        for pred, proj_name in records
    ]


@router.get("/history/{project_id}", response_model=List[PredictionHistoryResponse])
def get_project_history(
    project_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Retrieve prediction history for a specific authorized project."""
    project = verify_project_access(db, project_id, current_user)
    records = (
        db.query(PredictionHistory)
        .filter(PredictionHistory.project_id == project_id)
        .order_by(desc(PredictionHistory.created_at))
        .all()
    )

    return [
        PredictionHistoryResponse(
            id=pred.id,
            project_id=pred.project_id,
            project_name=project.name,
            predicted_delay_days=pred.predicted_delay_days,
            risk_category=pred.risk_category,
            confidence=pred.confidence,
            created_at=pred.created_at,
        )
        for pred in records
    ]


@router.post("/train", response_model=TrainingMetrics)
def train_model(
    fastapi_req: Request,
    admin_user: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    """Retrain ML models using organization projects (Admin only)."""
    projects = db.query(Project).filter(Project.organization_id == admin_user.organization_id).all()
    projects_list = [
        {
            "name": p.name,
            "planned_progress": p.planned_progress,
            "actual_progress": p.actual_progress,
            "total_workforce": p.total_workforce,
            "available_workforce": p.available_workforce,
            "equipment_availability": p.equipment_availability,
            "material_availability": p.material_availability,
            "weather_condition": p.weather_condition,
            "planned_start": p.planned_start,
            "planned_completion": p.planned_completion,
        }
        for p in projects
    ]

    trainer = ProjectModelTrainer()
    metrics = trainer.train_and_save(projects_list)

    predictor = getattr(fastapi_req.app.state, "predictor", None)
    if predictor:
        predictor.load_models()

    return TrainingMetrics(**metrics)
