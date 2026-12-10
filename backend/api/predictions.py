"""
Prediction inference, history tracking, and on-demand model training router.
"""
import json
from datetime import datetime
from typing import List
from fastapi import APIRouter, Depends, HTTPException, Request
from sqlalchemy.orm import Session
from sqlalchemy import desc
from backend.database import get_db
from backend.models_db import Project, PredictionHistory
from backend.schemas import (
    PredictionRequest,
    PredictionResponse,
    PredictionHistoryResponse,
    TrainingMetrics,
)
from backend.ml.trainer import ProjectModelTrainer

router = APIRouter(tags=["Predictions"])


@router.post("/predict", response_model=PredictionResponse)
def predict(request: PredictionRequest, fastapi_req: Request, db: Session = Depends(get_db)):
    """Run delay and risk prediction on a saved project or custom parameters."""
    predictor = getattr(fastapi_req.app.state, "predictor", None)
    if not predictor:
        from backend.ml.predictor import ProjectPredictor
        predictor = ProjectPredictor()
        predictor.load_models()

    project_name = None
    project_dict = {}

    if request.project_id:
        project = db.query(Project).filter(Project.id == request.project_id).first()
        if not project:
            raise HTTPException(status_code=404, detail=f"Project {request.project_id} not found.")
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
        # Inline prediction from request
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

    now = datetime.utcnow()

    # Save to PredictionHistory if linked to a project
    if request.project_id:
        history_entry = PredictionHistory(
            project_id=request.project_id,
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
def get_history(db: Session = Depends(get_db)):
    """Retrieve full prediction audit trail joined with project names."""
    records = (
        db.query(PredictionHistory, Project.name.label("project_name"))
        .join(Project, PredictionHistory.project_id == Project.id)
        .order_by(desc(PredictionHistory.created_at))
        .all()
    )

    results = []
    for pred, proj_name in records:
        results.append(
            PredictionHistoryResponse(
                id=pred.id,
                project_id=pred.project_id,
                project_name=proj_name,
                predicted_delay_days=pred.predicted_delay_days,
                risk_category=pred.risk_category,
                confidence=pred.confidence,
                created_at=pred.created_at,
            )
        )
    return results


@router.get("/history/{project_id}", response_model=List[PredictionHistoryResponse])
def get_project_history(project_id: int, db: Session = Depends(get_db)):
    """Retrieve prediction history for a specific project."""
    project = db.query(Project).filter(Project.id == project_id).first()
    if not project:
        raise HTTPException(status_code=404, detail=f"Project {project_id} not found.")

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
def train_model(fastapi_req: Request, db: Session = Depends(get_db)):
    """Retrain ML models using all current projects in the database."""
    projects = db.query(Project).all()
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

    # Reload predictor
    predictor = getattr(fastapi_req.app.state, "predictor", None)
    if predictor:
        predictor.load_models()

    return TrainingMetrics(**metrics)
