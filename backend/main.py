"""
SiteSense FastAPI Application Entry Point.
"""
from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from backend.config import get_cors_allowed_origins
from backend.database import create_tables, get_db_session
from backend.seed_data import seed_database
from backend.ml.trainer import ProjectModelTrainer
from backend.ml.predictor import ProjectPredictor
from backend.api import (
    admin,
    auth,
    calendars,
    daily_reports,
    dashboard,
    ingestion,
    insights,
    predictions,
    projects,
    schedule,
    shap_api,
    simulation,
)

# Global predictor instance
predictor = ProjectPredictor()


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Setup database tables on a fresh database (existing DBs use Alembic)
    create_tables()

    # Seed data if empty
    db = get_db_session()
    seed_database(db)
    db.close()

    # Train or load ML models
    trainer = ProjectModelTrainer()
    if not trainer.models_exist():
        db = get_db_session()
        from backend.models_db import Project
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
            for p in db.query(Project).all()
        ]
        db.close()
        trainer.train_and_save(projects_list)

    predictor.load_models()
    app.state.predictor = predictor
    yield


app = FastAPI(
    title="SiteSense API",
    description="AI-powered Construction Delay & Risk Prediction Backend",
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=get_cors_allowed_origins(),
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"],
    allow_headers=["Content-Type", "Authorization", "X-CSRF-Token"],
)

app.include_router(auth.router, prefix="/api")
app.include_router(admin.router, prefix="/api")
app.include_router(daily_reports.pm_router, prefix="/api")
app.include_router(daily_reports.admin_router, prefix="/api")
app.include_router(calendars.router, prefix="/api")
app.include_router(schedule.router, prefix="/api")
app.include_router(projects.router, prefix="/api")
app.include_router(dashboard.router, prefix="/api")
app.include_router(ingestion.router, prefix="/api/ingestion")
app.include_router(predictions.router, prefix="/api/predictions")
app.include_router(simulation.router, prefix="/api/simulation")
app.include_router(insights.router, prefix="/api/insights")
app.include_router(shap_api.router, prefix="/api/shap")


@app.get("/")
def root():
    return {
        "message": "SiteSense API v1.0",
        "status": "online",
        "docs": "/docs",
        "health": "/health",
    }


@app.get("/health")
def health():
    return {
        "status": "healthy",
        "database": "connected",
        "models_ready": predictor.ready,
    }
