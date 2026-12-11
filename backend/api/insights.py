"""
Executive insights, risk factor analysis, and AI-driven summary router.
"""
import json
from datetime import datetime, timezone
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from sqlalchemy import desc
from backend.database import get_db
from backend.dependencies import get_current_user, verify_project_access
from backend.models_db import Project, PredictionHistory, User
from backend.ml.recommender import ProjectRecommendationEngine

router = APIRouter(tags=["Insights"])


def generate_insight_summary(project: Project, latest_pred: PredictionHistory = None) -> str:
    delay_str = f"{latest_pred.predicted_delay_days:.1f} days" if latest_pred else "minimal"
    risk_str = latest_pred.risk_category if latest_pred else project.risk_level
    gap = project.planned_progress - project.actual_progress

    if project.status.lower() == "completed":
        return f"{project.name} has been successfully completed with 100% progress achieved."
    elif project.status.lower() == "on hold":
        return f"{project.name} is currently On Hold with workforce availability at {(project.available_workforce / max(1, project.total_workforce))*100:.0f}%. Urgent executive review is recommended."
    elif gap > 10 or risk_str.upper() == "HIGH":
        return (
            f"{project.name} is experiencing critical schedule slippage with a {gap:.1f}% progress deficit. "
            f"The AI pipeline projects an anticipated delay of {delay_str} under {risk_str} risk conditions."
        )
    elif gap > 3 or risk_str.upper() == "MEDIUM":
        return (
            f"{project.name} is tracking slightly behind baseline by {gap:.1f}%. "
            f"Expected delay is {delay_str}. Minor operational recalibrations are advised."
        )
    else:
        return (
            f"{project.name} is performing healthily with actual progress ({project.actual_progress:.1f}%) "
            f"closely aligned to plan ({project.planned_progress:.1f}%). Predicted delay is {delay_str}."
        )


def identify_risk_factors(project: Project) -> list:
    factors = []
    gap = project.planned_progress - project.actual_progress
    if gap > 5:
        severity = "High" if gap > 12 else "Medium"
        factors.append({
            "factor": "Schedule Slippage",
            "severity": severity,
            "description": f"Actual progress lags planned baseline by {gap:.1f}%."
        })

    wf_ratio = project.available_workforce / max(1, project.total_workforce)
    if wf_ratio < 0.8:
        severity = "High" if wf_ratio < 0.6 else "Medium"
        factors.append({
            "factor": "Workforce Depletion",
            "severity": severity,
            "description": f"Only {project.available_workforce}/{project.total_workforce} ({wf_ratio*100:.0f}%) workforce is currently available on site."
        })

    if project.equipment_availability < 75:
        severity = "High" if project.equipment_availability < 60 else "Medium"
        factors.append({
            "factor": "Equipment Shortage",
            "severity": severity,
            "description": f"Equipment operational rate is at {project.equipment_availability:.0f}%."
        })

    if project.material_availability < 75:
        severity = "High" if project.material_availability < 60 else "Medium"
        factors.append({
            "factor": "Material Supply Chain",
            "severity": severity,
            "description": f"Material availability is constrained at {project.material_availability:.0f}%."
        })

    if project.weather_condition == "Poor":
        factors.append({
            "factor": "Adverse Weather",
            "severity": "Medium",
            "description": "Poor regional weather conditions are reducing daily site productivity."
        })

    if not factors:
        factors.append({
            "factor": "No Major Hazards",
            "severity": "Low",
            "description": "All monitored operational metrics are within standard operating thresholds."
        })

    return factors


@router.get("/{project_id}")
def get_insights(
    project_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Retrieve structured AI operational insights, risk factors, and remediation advice."""
    project = verify_project_access(db, project_id, current_user)

    latest_pred = (
        db.query(PredictionHistory)
        .filter(PredictionHistory.project_id == project_id)
        .order_by(desc(PredictionHistory.created_at))
        .first()
    )

    summary = generate_insight_summary(project, latest_pred)
    risk_factors = identify_risk_factors(project)

    # Recommendations
    if latest_pred and latest_pred.recommendations_json:
        try:
            recommendations = json.loads(latest_pred.recommendations_json)
        except Exception:
            recommendations = []
    else:
        recommender = ProjectRecommendationEngine()
        p_dict = {
            "planned_progress": project.planned_progress,
            "actual_progress": project.actual_progress,
            "total_workforce": project.total_workforce,
            "available_workforce": project.available_workforce,
            "equipment_availability": project.equipment_availability,
            "material_availability": project.material_availability,
            "weather_condition": project.weather_condition,
        }
        delay = latest_pred.predicted_delay_days if latest_pred else 0.0
        recommendations = recommender.generate_recommendations(p_dict, delay)

    return {
        "project_id": project_id,
        "project_name": project.name,
        "summary": summary,
        "risk_factors": risk_factors,
        "recommendations": recommendations,
        "llm_available": False,
        "llm_message": "LLM integration (Ollama/Qwen) is planned for a future version.",
        "generated_at": datetime.now(timezone.utc).isoformat()
    }
