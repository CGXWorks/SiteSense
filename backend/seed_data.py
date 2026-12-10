"""Seed database with 25 realistic synthetic construction projects."""
import json
from datetime import datetime
from backend.models_db import Project, PredictionHistory


def _compute_delay(p: dict) -> float:
    """Synthetic delay formula derived from project metrics."""
    progress_gap = max(0, p["planned_progress"] - p["actual_progress"])
    workforce_ratio = p["available_workforce"] / max(1, p["total_workforce"])
    weather_score = {"Good": 1.0, "Fair": 0.7, "Poor": 0.4}.get(p["weather_condition"], 0.7)
    base_delay = progress_gap * 0.3
    resource_penalty = (
        (1 - workforce_ratio) * 5
        + (1 - p["equipment_availability"] / 100) * 3
        + (1 - p["material_availability"] / 100) * 3
    )
    weather_penalty = (1 - weather_score) * 4
    return max(0.0, base_delay + resource_penalty + weather_penalty)


def _risk_from_delay(delay: float) -> str:
    if delay < 1:
        return "Low"
    elif delay <= 3:
        return "Medium"
    else:
        return "High"


PROJECTS_DATA = [
    # --- 8 Active projects (mix of on-track and slightly behind) ---
    {
        "name": "Sunrise Residential Tower",
        "location": "Mumbai, Maharashtra",
        "project_manager": "Rajesh Kumar",
        "planned_start": "2024-01-15",
        "planned_completion": "2025-06-30",
        "actual_progress": 72.5,
        "planned_progress": 75.0,
        "total_workforce": 320,
        "available_workforce": 305,
        "equipment_availability": 92.0,
        "material_availability": 88.0,
        "weather_condition": "Good",
        "budget": 45000000.0,
        "status": "Active",
        "risk_level": "Low",
    },
    {
        "name": "Green Valley IT Park",
        "location": "Hyderabad, Telangana",
        "project_manager": "Priya Sharma",
        "planned_start": "2024-03-01",
        "planned_completion": "2025-09-30",
        "actual_progress": 55.0,
        "planned_progress": 60.0,
        "total_workforce": 450,
        "available_workforce": 420,
        "equipment_availability": 85.0,
        "material_availability": 90.0,
        "weather_condition": "Good",
        "budget": 120000000.0,
        "status": "Active",
        "risk_level": "Low",
    },
    {
        "name": "Harbor View Commercial Complex",
        "location": "Chennai, Tamil Nadu",
        "project_manager": "Suresh Babu",
        "planned_start": "2024-02-10",
        "planned_completion": "2025-08-15",
        "actual_progress": 48.0,
        "planned_progress": 55.0,
        "total_workforce": 280,
        "available_workforce": 250,
        "equipment_availability": 78.0,
        "material_availability": 82.0,
        "weather_condition": "Fair",
        "budget": 68000000.0,
        "status": "Active",
        "risk_level": "Medium",
    },
    {
        "name": "Metro Rail Station Block C",
        "location": "Delhi, NCR",
        "project_manager": "Amit Singh",
        "planned_start": "2023-11-01",
        "planned_completion": "2025-04-30",
        "actual_progress": 80.0,
        "planned_progress": 83.0,
        "total_workforce": 600,
        "available_workforce": 575,
        "equipment_availability": 90.0,
        "material_availability": 95.0,
        "weather_condition": "Good",
        "budget": 250000000.0,
        "status": "Active",
        "risk_level": "Low",
    },
    {
        "name": "Riverside Luxury Apartments",
        "location": "Pune, Maharashtra",
        "project_manager": "Neha Joshi",
        "planned_start": "2024-04-01",
        "planned_completion": "2025-12-31",
        "actual_progress": 32.0,
        "planned_progress": 38.0,
        "total_workforce": 180,
        "available_workforce": 160,
        "equipment_availability": 80.0,
        "material_availability": 75.0,
        "weather_condition": "Fair",
        "budget": 32000000.0,
        "status": "Active",
        "risk_level": "Medium",
    },
    {
        "name": "Smart City Infrastructure Phase I",
        "location": "Ahmedabad, Gujarat",
        "project_manager": "Vikram Patel",
        "planned_start": "2024-01-01",
        "planned_completion": "2025-03-31",
        "actual_progress": 90.0,
        "planned_progress": 92.0,
        "total_workforce": 350,
        "available_workforce": 340,
        "equipment_availability": 95.0,
        "material_availability": 93.0,
        "weather_condition": "Good",
        "budget": 85000000.0,
        "status": "Active",
        "risk_level": "Low",
    },
    {
        "name": "Bharat Highway Expansion NH-48",
        "location": "Bengaluru, Karnataka",
        "project_manager": "Rajan Nair",
        "planned_start": "2023-09-01",
        "planned_completion": "2025-06-30",
        "actual_progress": 70.0,
        "planned_progress": 72.0,
        "total_workforce": 500,
        "available_workforce": 480,
        "equipment_availability": 88.0,
        "material_availability": 85.0,
        "weather_condition": "Good",
        "budget": 180000000.0,
        "status": "Active",
        "risk_level": "Low",
    },
    {
        "name": "Educational Hub Phase II",
        "location": "Jaipur, Rajasthan",
        "project_manager": "Meera Gupta",
        "planned_start": "2024-05-01",
        "planned_completion": "2026-01-31",
        "actual_progress": 22.0,
        "planned_progress": 28.0,
        "total_workforce": 150,
        "available_workforce": 130,
        "equipment_availability": 70.0,
        "material_availability": 72.0,
        "weather_condition": "Fair",
        "budget": 25000000.0,
        "status": "Active",
        "risk_level": "Medium",
    },
    # --- 7 At Risk projects ---
    {
        "name": "Coastal Defense Seawall",
        "location": "Visakhapatnam, Andhra Pradesh",
        "project_manager": "Krishna Reddy",
        "planned_start": "2024-01-01",
        "planned_completion": "2025-05-31",
        "actual_progress": 35.0,
        "planned_progress": 58.0,
        "total_workforce": 240,
        "available_workforce": 190,
        "equipment_availability": 65.0,
        "material_availability": 60.0,
        "weather_condition": "Poor",
        "budget": 95000000.0,
        "status": "At Risk",
        "risk_level": "High",
    },
    {
        "name": "Airport Terminal Expansion T3",
        "location": "Kolkata, West Bengal",
        "project_manager": "Debashish Ghosh",
        "planned_start": "2023-07-01",
        "planned_completion": "2025-01-31",
        "actual_progress": 60.0,
        "planned_progress": 85.0,
        "total_workforce": 700,
        "available_workforce": 550,
        "equipment_availability": 72.0,
        "material_availability": 65.0,
        "weather_condition": "Fair",
        "budget": 320000000.0,
        "status": "At Risk",
        "risk_level": "High",
    },
    {
        "name": "Industrial Corridor Warehouse",
        "location": "Surat, Gujarat",
        "project_manager": "Hardik Shah",
        "planned_start": "2024-02-01",
        "planned_completion": "2025-04-30",
        "actual_progress": 42.0,
        "planned_progress": 65.0,
        "total_workforce": 200,
        "available_workforce": 155,
        "equipment_availability": 68.0,
        "material_availability": 70.0,
        "weather_condition": "Fair",
        "budget": 42000000.0,
        "status": "At Risk",
        "risk_level": "High",
    },
    {
        "name": "Medical Research Center",
        "location": "Lucknow, Uttar Pradesh",
        "project_manager": "Dr. Anjali Singh",
        "planned_start": "2023-10-01",
        "planned_completion": "2025-03-31",
        "actual_progress": 55.0,
        "planned_progress": 78.0,
        "total_workforce": 180,
        "available_workforce": 140,
        "equipment_availability": 60.0,
        "material_availability": 55.0,
        "weather_condition": "Poor",
        "budget": 75000000.0,
        "status": "At Risk",
        "risk_level": "High",
    },
    {
        "name": "Canal Irrigation Upgrade",
        "location": "Nagpur, Maharashtra",
        "project_manager": "Sunil Bhosale",
        "planned_start": "2024-01-15",
        "planned_completion": "2025-07-31",
        "actual_progress": 28.0,
        "planned_progress": 48.0,
        "total_workforce": 300,
        "available_workforce": 240,
        "equipment_availability": 75.0,
        "material_availability": 68.0,
        "weather_condition": "Poor",
        "budget": 58000000.0,
        "status": "At Risk",
        "risk_level": "High",
    },
    {
        "name": "Sports Stadium Renovation",
        "location": "Bhopal, Madhya Pradesh",
        "project_manager": "Arun Tiwari",
        "planned_start": "2024-03-01",
        "planned_completion": "2025-08-31",
        "actual_progress": 30.0,
        "planned_progress": 50.0,
        "total_workforce": 220,
        "available_workforce": 170,
        "equipment_availability": 70.0,
        "material_availability": 65.0,
        "weather_condition": "Fair",
        "budget": 35000000.0,
        "status": "At Risk",
        "risk_level": "High",
    },
    {
        "name": "Underground Water Pipeline",
        "location": "Coimbatore, Tamil Nadu",
        "project_manager": "Selvam Murugan",
        "planned_start": "2024-02-15",
        "planned_completion": "2025-06-30",
        "actual_progress": 38.0,
        "planned_progress": 55.0,
        "total_workforce": 160,
        "available_workforce": 125,
        "equipment_availability": 72.0,
        "material_availability": 60.0,
        "weather_condition": "Fair",
        "budget": 28000000.0,
        "status": "At Risk",
        "risk_level": "High",
    },
    # --- 5 Completed projects ---
    {
        "name": "Central Business District Tower",
        "location": "Mumbai, Maharashtra",
        "project_manager": "Alok Mehta",
        "planned_start": "2022-01-01",
        "planned_completion": "2024-01-31",
        "actual_progress": 100.0,
        "planned_progress": 100.0,
        "total_workforce": 400,
        "available_workforce": 400,
        "equipment_availability": 95.0,
        "material_availability": 98.0,
        "weather_condition": "Good",
        "budget": 150000000.0,
        "status": "Completed",
        "risk_level": "Low",
    },
    {
        "name": "National Expressway Bridge",
        "location": "Nashik, Maharashtra",
        "project_manager": "Ramesh Kulkarni",
        "planned_start": "2021-06-01",
        "planned_completion": "2023-12-31",
        "actual_progress": 100.0,
        "planned_progress": 100.0,
        "total_workforce": 550,
        "available_workforce": 550,
        "equipment_availability": 92.0,
        "material_availability": 95.0,
        "weather_condition": "Good",
        "budget": 220000000.0,
        "status": "Completed",
        "risk_level": "Low",
    },
    {
        "name": "Corporate Campus Phase I",
        "location": "Bengaluru, Karnataka",
        "project_manager": "Kavitha Rao",
        "planned_start": "2022-04-01",
        "planned_completion": "2024-03-31",
        "actual_progress": 100.0,
        "planned_progress": 100.0,
        "total_workforce": 300,
        "available_workforce": 300,
        "equipment_availability": 90.0,
        "material_availability": 92.0,
        "weather_condition": "Good",
        "budget": 95000000.0,
        "status": "Completed",
        "risk_level": "Low",
    },
    {
        "name": "Sewage Treatment Plant",
        "location": "Hyderabad, Telangana",
        "project_manager": "Nagaraju Yadav",
        "planned_start": "2022-09-01",
        "planned_completion": "2024-02-28",
        "actual_progress": 100.0,
        "planned_progress": 100.0,
        "total_workforce": 180,
        "available_workforce": 180,
        "equipment_availability": 88.0,
        "material_availability": 90.0,
        "weather_condition": "Good",
        "budget": 45000000.0,
        "status": "Completed",
        "risk_level": "Low",
    },
    {
        "name": "Luxury Hotel & Convention Center",
        "location": "Goa",
        "project_manager": "Maria Fernandes",
        "planned_start": "2022-01-01",
        "planned_completion": "2024-06-30",
        "actual_progress": 100.0,
        "planned_progress": 100.0,
        "total_workforce": 350,
        "available_workforce": 350,
        "equipment_availability": 94.0,
        "material_availability": 96.0,
        "weather_condition": "Good",
        "budget": 180000000.0,
        "status": "Completed",
        "risk_level": "Low",
    },
    # --- 3 On Hold projects ---
    {
        "name": "Residential Township Block D",
        "location": "Chandigarh, Punjab",
        "project_manager": "Gurpreet Singh",
        "planned_start": "2024-01-01",
        "planned_completion": "2025-12-31",
        "actual_progress": 15.0,
        "planned_progress": 40.0,
        "total_workforce": 200,
        "available_workforce": 20,
        "equipment_availability": 30.0,
        "material_availability": 25.0,
        "weather_condition": "Poor",
        "budget": 55000000.0,
        "status": "On Hold",
        "risk_level": "High",
    },
    {
        "name": "River Front Development",
        "location": "Patna, Bihar",
        "project_manager": "Ravi Shankar",
        "planned_start": "2023-12-01",
        "planned_completion": "2025-11-30",
        "actual_progress": 10.0,
        "planned_progress": 35.0,
        "total_workforce": 250,
        "available_workforce": 30,
        "equipment_availability": 20.0,
        "material_availability": 15.0,
        "weather_condition": "Poor",
        "budget": 70000000.0,
        "status": "On Hold",
        "risk_level": "High",
    },
    {
        "name": "Solar Power Plant Infrastructure",
        "location": "Jaisalmer, Rajasthan",
        "project_manager": "Pooja Vyas",
        "planned_start": "2024-02-01",
        "planned_completion": "2025-10-31",
        "actual_progress": 20.0,
        "planned_progress": 45.0,
        "total_workforce": 120,
        "available_workforce": 15,
        "equipment_availability": 40.0,
        "material_availability": 35.0,
        "weather_condition": "Fair",
        "budget": 90000000.0,
        "status": "On Hold",
        "risk_level": "High",
    },
    # --- 2 extra High Risk ---
    {
        "name": "Deep Sea Port Expansion",
        "location": "Kandla, Gujarat",
        "project_manager": "Nilesh Parmar",
        "planned_start": "2023-06-01",
        "planned_completion": "2025-05-31",
        "actual_progress": 30.0,
        "planned_progress": 65.0,
        "total_workforce": 800,
        "available_workforce": 550,
        "equipment_availability": 55.0,
        "material_availability": 50.0,
        "weather_condition": "Poor",
        "budget": 500000000.0,
        "status": "At Risk",
        "risk_level": "High",
    },
    {
        "name": "Flood Control Embankment",
        "location": "Brahmaputra, Assam",
        "project_manager": "Bhupen Deka",
        "planned_start": "2024-03-01",
        "planned_completion": "2025-09-30",
        "actual_progress": 18.0,
        "planned_progress": 50.0,
        "total_workforce": 350,
        "available_workforce": 240,
        "equipment_availability": 50.0,
        "material_availability": 45.0,
        "weather_condition": "Poor",
        "budget": 125000000.0,
        "status": "At Risk",
        "risk_level": "High",
    },
]


def seed_database(db_session):
    """Seed DB with projects and prediction history if empty."""
    existing = db_session.query(Project).count()
    if existing > 0:
        return  # Already seeded

    created_projects = []
    for data in PROJECTS_DATA:
        project = Project(**data)
        db_session.add(project)
        db_session.flush()  # get .id assigned
        created_projects.append(project)

    db_session.commit()

    # Create PredictionHistory for each project
    for project in created_projects:
        p = {
            "planned_progress": project.planned_progress,
            "actual_progress": project.actual_progress,
            "available_workforce": project.available_workforce,
            "total_workforce": project.total_workforce,
            "equipment_availability": project.equipment_availability,
            "material_availability": project.material_availability,
            "weather_condition": project.weather_condition,
        }
        delay = _compute_delay(p)
        risk = _risk_from_delay(delay)

        recs = []
        progress_gap = max(0, project.planned_progress - project.actual_progress)
        workforce_ratio = project.available_workforce / max(1, project.total_workforce)
        if progress_gap > 10:
            recs.append("Progress is significantly behind schedule. Consider adding resources.")
        if workforce_ratio < 0.7:
            recs.append("Workforce availability is below optimal. Deploy additional workers.")
        if project.equipment_availability < 70:
            recs.append("Equipment availability is low. Schedule maintenance or procure additional equipment.")
        if project.material_availability < 70:
            recs.append("Material supply is insufficient. Expedite material delivery.")
        if project.weather_condition == "Poor":
            recs.append("Poor weather conditions detected. Adjust schedule and add weather-resistant measures.")
        if not recs:
            recs.append("Project is on track. Continue monitoring key indicators.")

        pred = PredictionHistory(
            project_id=project.id,
            predicted_delay_days=round(delay, 2),
            risk_category=risk,
            confidence="Medium",
            shap_values_json=None,
            recommendations_json=json.dumps(recs),
        )
        db_session.add(pred)

    db_session.commit()
