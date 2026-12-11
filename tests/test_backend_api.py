"""Comprehensive integration test suite for SiteSense Backend API (isolated test DB)."""
import os
import pytest
from pathlib import Path
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from backend.main import app
import backend.database as db_module
from backend.bootstrap_admin import bootstrap_initial_admin
from backend.config import get_csrf_cookie_name
from backend.models_db import Project, PredictionHistory, SimulationHistory, UploadedDataset, ImportedRecord


@pytest.fixture(scope="module")
def client(tmp_path_factory):
    """Create an authenticated Admin TestClient backed by an isolated temporary SQLite database."""
    db_dir = tmp_path_factory.mktemp("backend_api_db")
    db_file = db_dir / "test_api_isolated.db"
    iso_url = f"sqlite:///{db_file.resolve().as_posix()}"

    prev_db_url = os.environ.get("DATABASE_URL")
    prev_jwt_secret = os.environ.get("JWT_SECRET_KEY")
    os.environ["DATABASE_URL"] = iso_url
    os.environ["JWT_SECRET_KEY"] = "test-only-ephemeral-secret-key-for-pytest-32bytes"
    db_module.configure_database(iso_url)

    try:
        with TestClient(app) as test_client:
            db = db_module.get_db_session()
            try:
                bootstrap_initial_admin(
                    db,
                    email="admin@sitesense-test.local",
                    password="TestAdminPassword123!",
                    full_name="Test Admin",
                    org_name="Test Construction Org",
                )
            finally:
                db.close()

            login_res = test_client.post(
                "/api/auth/login",
                json={"email": "admin@sitesense-test.local", "password": "TestAdminPassword123!"},
            )
            assert login_res.status_code == 200, login_res.text
            csrf_token = test_client.cookies.get(get_csrf_cookie_name())
            assert csrf_token
            test_client.headers["X-CSRF-Token"] = csrf_token
            yield test_client
    finally:
        db_module.engine.dispose()
        if prev_db_url is None:
            os.environ.pop("DATABASE_URL", None)
        else:
            os.environ["DATABASE_URL"] = prev_db_url
        if prev_jwt_secret is None:
            os.environ.pop("JWT_SECRET_KEY", None)
        else:
            os.environ["JWT_SECRET_KEY"] = prev_jwt_secret
        db_module.configure_database(prev_db_url)


# 1. Structure Verification
def test_backend_structure():
    base_dir = Path("d:/SiteSense_R")
    expected_files = [
        base_dir / "backend" / "__init__.py",
        base_dir / "backend" / "database.py",
        base_dir / "backend" / "models_db.py",
        base_dir / "backend" / "schemas.py",
        base_dir / "backend" / "seed_data.py",
        base_dir / "backend" / "main.py",
        base_dir / "backend" / "api" / "__init__.py",
        base_dir / "backend" / "api" / "projects.py",
        base_dir / "backend" / "api" / "dashboard.py",
        base_dir / "backend" / "api" / "ingestion.py",
        base_dir / "backend" / "api" / "predictions.py",
        base_dir / "backend" / "api" / "simulation.py",
        base_dir / "backend" / "api" / "insights.py",
        base_dir / "backend" / "api" / "shap_api.py",
        base_dir / "backend" / "ml" / "__init__.py",
        base_dir / "backend" / "ml" / "models.py",
        base_dir / "backend" / "ml" / "preprocessor.py",
        base_dir / "backend" / "ml" / "pipeline.py",
        base_dir / "backend" / "ml" / "recommender.py",
        base_dir / "backend" / "ml" / "confidence.py",
        base_dir / "backend" / "ml" / "trainer.py",
        base_dir / "backend" / "ml" / "shap_explainer.py",
        base_dir / "backend" / "ml" / "predictor.py",
        base_dir / "data" / "sample_dataset.csv",
    ]
    for file_path in expected_files:
        assert file_path.exists(), f"Missing required file: {file_path}"


# 2. Dashboard Endpoints
def test_dashboard_stats(client):
    res = client.get("/api/dashboard/stats")
    assert res.status_code == 200, res.text
    data = res.json()
    assert "total_projects" in data
    assert data["total_projects"] > 0
    assert "active_projects" in data
    assert "at_risk_projects" in data
    assert "completed_projects" in data
    assert "on_hold_projects" in data
    assert "avg_predicted_delay" in data
    assert "avg_actual_progress" in data
    assert "avg_planned_progress" in data
    assert "risk_distribution" in data
    assert isinstance(data["risk_distribution"], dict)
    assert "status_distribution" in data
    assert isinstance(data["status_distribution"], dict)


def test_dashboard_progress_overview(client):
    res = client.get("/api/dashboard/progress-overview")
    assert res.status_code == 200, res.text
    data = res.json()
    assert isinstance(data, list)
    assert len(data) > 0
    first = data[0]
    assert "id" in first
    assert "project_name" in first
    assert "planned_progress" in first
    assert "actual_progress" in first
    assert "risk_level" in first
    assert "status" in first
    assert "progress_gap" in first


# 3. Projects CRUD & Filters
def test_projects_filtering(client):
    # Filter by status: Active
    res_active = client.get("/api/projects?status=Active")
    assert res_active.status_code == 200
    active_projects = res_active.json()
    assert all(p["status"].lower() == "active" for p in active_projects)

    # Filter by risk: High
    res_high = client.get("/api/projects?risk_level=High")
    assert res_high.status_code == 200
    high_projects = res_high.json()
    assert all(p["risk_level"].lower() == "high" for p in high_projects)


def test_projects_crud_lifecycle(client):
    # Create project
    payload = {
        "name": "Integration Test Tower",
        "location": "Pune, Maharashtra",
        "project_manager": "Test Lead",
        "planned_start": "2024-03-01",
        "planned_completion": "2025-09-30",
        "actual_progress": 35.0,
        "planned_progress": 45.0,
        "total_workforce": 200,
        "available_workforce": 170,
        "equipment_availability": 85.0,
        "material_availability": 80.0,
        "weather_condition": "Fair",
        "budget": 50000000.0,
        "status": "Active",
        "risk_level": "Medium"
    }
    res_create = client.post("/api/projects", json=payload)
    assert res_create.status_code == 201, res_create.text
    created = res_create.json()
    proj_id = created["id"]
    assert created["name"] == payload["name"]
    assert created["budget"] == payload["budget"]

    # Read project
    res_get = client.get(f"/api/projects/{proj_id}")
    assert res_get.status_code == 200
    assert res_get.json()["id"] == proj_id

    # Update project
    update_payload = {
        "actual_progress": 42.0,
        "status": "At Risk",
        "risk_level": "High"
    }
    res_update = client.put(f"/api/projects/{proj_id}", json=update_payload)
    assert res_update.status_code == 200
    updated = res_update.json()
    assert updated["actual_progress"] == 42.0
    assert updated["status"] == "At Risk"
    assert updated["risk_level"] == "High"

    # Delete project
    res_delete = client.delete(f"/api/projects/{proj_id}")
    assert res_delete.status_code == 200
    assert res_delete.json()["id"] == proj_id

    # Verify not found
    res_verify = client.get(f"/api/projects/{proj_id}")
    assert res_verify.status_code == 404


# 4. Predictions: Predict and History
def test_predictions_with_project_id(client):
    # Pick first project
    res_projs = client.get("/api/projects")
    assert res_projs.status_code == 200
    projs = res_projs.json()
    assert len(projs) > 0
    project_id = projs[0]["id"]

    res_pred = client.post("/api/predictions/predict", json={"project_id": project_id})
    assert res_pred.status_code == 200, res_pred.text
    pred = res_pred.json()
    assert pred["project_id"] == project_id
    assert "predicted_delay_days" in pred
    assert isinstance(pred["predicted_delay_days"], (int, float))
    assert pred["risk_category"] in ["Low", "Medium", "High"]
    assert pred["confidence"] in ["High", "Medium", "Low"]
    assert isinstance(pred["recommendations"], list)
    assert "feature_importance" in pred


def test_predictions_inline_features(client):
    payload = {
        "planned_progress": 70.0,
        "actual_progress": 50.0,
        "total_workforce": 150,
        "available_workforce": 110,
        "equipment_availability": 75.0,
        "material_availability": 70.0,
        "weather_condition": "Poor",
        "planned_start": "2024-01-01",
        "planned_completion": "2024-12-31"
    }
    res_pred = client.post("/api/predictions/predict", json=payload)
    assert res_pred.status_code == 200, res_pred.text
    pred = res_pred.json()
    assert pred["project_id"] is None
    assert "predicted_delay_days" in pred
    assert pred["risk_category"] in ["Low", "Medium", "High"]
    assert len(pred["recommendations"]) > 0


def test_predictions_history(client):
    res = client.get("/api/predictions/history")
    assert res.status_code == 200, res.text
    hist = res.json()
    assert isinstance(hist, list)
    assert len(hist) > 0
    first = hist[0]
    assert "project_id" in first
    assert "predicted_delay_days" in first
    assert "risk_category" in first
    assert "confidence" in first


# 5. Simulation
def test_simulation_simulate(client):
    res_projs = client.get("/api/projects")
    project_id = res_projs.json()[0]["id"]

    sim_payload = {
        "project_id": project_id,
        "workforce_availability": 95.0,
        "equipment_availability": 95.0,
        "material_availability": 95.0
    }
    res = client.post("/api/simulation/simulate", json=sim_payload)
    assert res.status_code == 200, res.text
    data = res.json()
    assert data["project_id"] == project_id
    assert "original_delay" in data
    assert "simulated_delay" in data
    assert "delay_change" in data
    assert "delay_change_pct" in data
    assert "original_risk" in data
    assert "simulated_risk" in data
    assert isinstance(data["recommendations"], list)


# 6. Insights
def test_project_insights(client):
    res_projs = client.get("/api/projects")
    project_id = res_projs.json()[0]["id"]

    res = client.get(f"/api/insights/{project_id}")
    assert res.status_code == 200, res.text
    data = res.json()
    assert data["project_id"] == project_id
    assert "summary" in data or "executive_summary" in data
    assert "risk_factors" in data
    assert isinstance(data["risk_factors"], list)
    assert "recommendations" in data
    assert isinstance(data["recommendations"], list)


# 7. SHAP Explanations
def test_shap_global_importance(client):
    res = client.get("/api/shap/global/importance")
    assert res.status_code == 200, res.text
    data = res.json()
    assert "global_importance" in data
    assert len(data["global_importance"]) > 0
    item = data["global_importance"][0]
    assert "feature" in item
    assert "label" in item
    assert "importance" in item


def test_shap_project_explanation(client):
    res_projs = client.get("/api/projects")
    project_id = res_projs.json()[0]["id"]

    res = client.get(f"/api/shap/{project_id}")
    assert res.status_code == 200, res.text
    data = res.json()
    assert data["project_id"] == project_id
    assert "explanation" in data
    assert "feature_importance" in data["explanation"]


# 8. Ingestion Workflow (Upload, Validate, Import)
def test_ingestion_workflow(client):
    csv_path = Path("d:/SiteSense_R/data/sample_dataset.csv")
    assert csv_path.exists()

    # Step 1: Upload
    with open(csv_path, "rb") as f:
        res_upload = client.post(
            "/api/ingestion/upload",
            files={"file": ("sample_dataset.csv", f, "text/csv")}
        )
    assert res_upload.status_code == 200, res_upload.text
    upload_data = res_upload.json()
    upload_id = upload_data["upload_id"]
    suggested_mappings = upload_data["suggested_mappings"]
    assert upload_id is not None
    assert upload_data["row_count"] == 10
    assert len(suggested_mappings) > 0

    # Ensure project_name is mapped
    assert any(target == "project_name" for target in suggested_mappings.values()), \
        f"project_name mapping missing: {suggested_mappings}"

    # Step 2: Validate
    val_payload = {
        "upload_id": upload_id,
        "mappings": suggested_mappings
    }
    res_val = client.post("/api/ingestion/validate", json=val_payload)
    assert res_val.status_code == 200, res_val.text
    val_data = res_val.json()
    assert val_data["valid_rows"] == 10
    assert val_data["invalid_rows"] == 0
    assert val_data["is_ready_for_import"] is True

    # Step 3: Import
    imp_payload = {
        "upload_id": upload_id,
        "mappings": suggested_mappings
    }
    res_imp = client.post("/api/ingestion/import", json=imp_payload)
    assert res_imp.status_code == 200, res_imp.text
    imp_data = res_imp.json()
    assert imp_data["total_records"] == 10
    assert imp_data["imported_records"] == 10
    assert imp_data["rejected_records"] == 0


# 9. SQLite Persistence across Re-instantiation
def test_sqlite_persistence_across_reinstantiation(client):
    """Verify that records written to SQLite persist across engine & session teardown."""
    test_proj_name = "Persistence Test Structure"
    iso_url = db_module.DATABASE_URL

    # 1. Instantiate engine A and insert project
    engine_a = create_engine(iso_url, connect_args={"check_same_thread": False})
    Session_A = sessionmaker(bind=engine_a)
    db_a = Session_A()

    proj = Project(
        name=test_proj_name,
        location="Bhopal, MP",
        project_manager="Persistent PM",
        planned_start="2024-04-01",
        planned_completion="2025-04-01",
        actual_progress=50.0,
        planned_progress=60.0,
        total_workforce=120,
        available_workforce=100,
        equipment_availability=90.0,
        material_availability=85.0,
        weather_condition="Good",
        budget=25000000.0,
        status="Active",
        risk_level="Low"
    )
    db_a.add(proj)
    db_a.commit()
    inserted_id = proj.id
    db_a.close()
    engine_a.dispose()

    # 2. Re-instantiate completely fresh engine B and session B
    engine_b = create_engine(iso_url, connect_args={"check_same_thread": False})
    Session_B = sessionmaker(bind=engine_b)
    db_b = Session_B()

    loaded_proj = db_b.query(Project).filter(Project.id == inserted_id).first()
    assert loaded_proj is not None, "Project failed to persist across session re-instantiation"
    assert loaded_proj.name == test_proj_name
    assert loaded_proj.budget == 25000000.0

    # Cleanup persistence test record
    db_b.delete(loaded_proj)
    db_b.commit()
    db_b.close()
    engine_b.dispose()
