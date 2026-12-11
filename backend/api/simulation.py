"""
What-If Resource Simulation Router with RBAC project access enforcement.
"""
import json
from datetime import datetime, timezone
from fastapi import APIRouter, Depends, Request
from sqlalchemy.orm import Session
from sqlalchemy import desc
from backend.database import get_db
from backend.dependencies import get_current_user, verify_project_access
from backend.models_db import Project, ProjectAssignment, SimulationHistory, User
from backend.schemas import SimulationRequest, SimulationResponse

router = APIRouter(tags=["Simulation"])


@router.post("/simulate", response_model=SimulationResponse)
def simulate(
    request: SimulationRequest,
    fastapi_req: Request,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Run what-if simulation for an authorized project."""
    project = verify_project_access(db, request.project_id, current_user)

    predictor = getattr(fastapi_req.app.state, "predictor", None)
    if not predictor:
        from backend.ml.predictor import ProjectPredictor
        predictor = ProjectPredictor()
        predictor.load_models()

    orig_dict = {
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
    orig_delay, orig_risk, _, _ = predictor.predict(orig_dict)

    new_avail_workforce = int(project.total_workforce * (request.workforce_availability / 100.0))
    sim_dict = dict(orig_dict)
    sim_dict["available_workforce"] = new_avail_workforce
    sim_dict["equipment_availability"] = request.equipment_availability
    sim_dict["material_availability"] = request.material_availability

    sim_delay, sim_risk, _, sim_recs = predictor.predict(sim_dict)

    delay_change = round(orig_delay - sim_delay, 2)
    delay_change_pct = round((delay_change / max(orig_delay, 0.01)) * 100.0, 1) if orig_delay > 0 else 0.0

    params = {
        "workforce_availability": request.workforce_availability,
        "equipment_availability": request.equipment_availability,
        "material_availability": request.material_availability,
    }
    history_entry = SimulationHistory(
        project_id=project.id,
        original_delay=orig_delay,
        simulated_delay=sim_delay,
        original_risk=orig_risk,
        simulated_risk=sim_risk,
        simulation_params_json=json.dumps(params),
        created_at=datetime.now(timezone.utc),
    )
    db.add(history_entry)
    db.commit()

    return SimulationResponse(
        project_id=project.id,
        project_name=project.name,
        original_delay=orig_delay,
        simulated_delay=sim_delay,
        delay_change=delay_change,
        delay_change_pct=delay_change_pct,
        original_risk=orig_risk,
        simulated_risk=sim_risk,
        recommendations=sim_recs,
    )


@router.get("/history")
def get_simulation_history(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Retrieve historical simulations scoped to authorized projects."""
    query = (
        db.query(SimulationHistory, Project.name.label("project_name"))
        .join(Project, SimulationHistory.project_id == Project.id)
        .filter(Project.organization_id == current_user.organization_id)
    )
    if current_user.role != "ADMIN":
        query = query.join(
            ProjectAssignment,
            (ProjectAssignment.project_id == Project.id)
            & (ProjectAssignment.user_id == current_user.id)
            & (ProjectAssignment.is_active.is_(True)),
        )

    sims = query.order_by(desc(SimulationHistory.created_at)).all()
    return [
        {
            "id": s.id,
            "project_id": s.project_id,
            "project_name": proj_name,
            "original_delay": s.original_delay,
            "simulated_delay": s.simulated_delay,
            "delay_change": round(s.original_delay - s.simulated_delay, 2),
            "original_risk": s.original_risk,
            "simulated_risk": s.simulated_risk,
            "simulation_params": json.loads(s.simulation_params_json),
            "created_at": s.created_at,
        }
        for s, proj_name in sims
    ]
