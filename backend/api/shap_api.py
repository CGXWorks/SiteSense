"""
SHAP Explainability API Router.
Provides global feature importance rankings and local per-project impact breakdowns.
"""
from fastapi import APIRouter, Depends, Request
from sqlalchemy.orm import Session
from backend.database import get_db
from backend.dependencies import get_current_user, verify_project_access
from backend.models_db import User

router = APIRouter(tags=["SHAP Explainability"])

DEFAULT_GLOBAL_IMPORTANCE = [
    {"feature": "progress_gap", "label": "Progress Gap (Planned - Actual)", "importance": 0.35},
    {"feature": "workforce_ratio", "label": "Workforce Availability Ratio", "importance": 0.20},
    {"feature": "equipment_availability", "label": "Equipment Availability (%)", "importance": 0.15},
    {"feature": "material_availability", "label": "Material Availability (%)", "importance": 0.12},
    {"feature": "weather_score", "label": "Weather Condition Impact", "importance": 0.10},
    {"feature": "planned_progress", "label": "Planned Progress Baseline", "importance": 0.04},
    {"feature": "actual_progress", "label": "Actual Current Progress", "importance": 0.03},
    {"feature": "project_duration_days", "label": "Planned Project Duration", "importance": 0.01},
]


@router.get("/global/importance")
def get_global_importance(fastapi_req: Request, _current_user: User = Depends(get_current_user)):
    """Retrieve global feature importance for the XGBoost Delay Model."""
    predictor = getattr(fastapi_req.app.state, "predictor", None)
    if predictor and predictor.ready and predictor.delay_model:
        try:
            importances = predictor.delay_model.model.feature_importances_
            from backend.ml.preprocessor import FEATURES
            data = []
            for feat, val in zip(FEATURES, importances):
                data.append({
                    "feature": feat,
                    "label": feat.replace("_", " ").title(),
                    "importance": round(float(val), 4)
                })
            data.sort(key=lambda x: x["importance"], reverse=True)
            return {"global_importance": data, "method": "XGBoost Feature Importances"}
        except Exception:
            pass

    return {"global_importance": DEFAULT_GLOBAL_IMPORTANCE, "method": "Rule-based Domain Prior"}


@router.get("/{project_id}")
def get_shap_explanation(
    project_id: int,
    fastapi_req: Request,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Retrieve local SHAP feature impact breakdown for an authorized project."""
    project = verify_project_access(db, project_id, current_user)

    predictor = getattr(fastapi_req.app.state, "predictor", None)
    if not predictor:
        from backend.ml.predictor import ProjectPredictor
        predictor = ProjectPredictor()
        predictor.load_models()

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

    explanation = predictor.explain(project_dict)

    return {
        "project_id": project_id,
        "project_name": project.name,
        "explanation": explanation
    }
