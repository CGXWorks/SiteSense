"""
Safe Alembic adoption and migration helper for existing SiteSense databases.
Verifies schema compatibility against the 0001 baseline before stamping, then upgrades to head.
"""
from typing import Dict, Set
from alembic import command
from alembic.config import Config
from sqlalchemy import inspect
from backend.config import BASE_DIR, normalize_database_url
from backend.database import create_configured_engine

BASELINE_REQUIRED_COLUMNS: Dict[str, Set[str]] = {
    "projects": {
        "id", "name", "location", "project_manager", "planned_start", "planned_completion",
        "actual_progress", "planned_progress", "total_workforce", "available_workforce",
        "equipment_availability", "material_availability", "weather_condition",
        "budget", "status", "risk_level", "created_at", "updated_at",
    },
    "prediction_history": {
        "id", "project_id", "predicted_delay_days", "risk_category", "confidence",
        "shap_values_json", "recommendations_json", "created_at",
    },
    "simulation_history": {
        "id", "project_id", "original_delay", "simulated_delay", "original_risk",
        "simulated_risk", "simulation_params_json", "created_at",
    },
    "uploaded_datasets": {
        "id", "filename", "total_records", "imported_records", "rejected_records",
        "status", "created_at",
    },
    "imported_records": {
        "id", "dataset_id", "project_name", "location", "planned_progress",
        "actual_progress", "workforce_total", "workforce_available",
        "equipment_availability", "material_availability", "weather_condition",
        "delay_days", "imported_at",
    },
}


def build_alembic_config(database_url: str) -> Config:
    cfg = Config(str(BASE_DIR / "alembic.ini"))
    cfg.set_main_option("script_location", str(BASE_DIR / "alembic"))
    cfg.set_main_option("sqlalchemy.url", normalize_database_url(database_url))
    return cfg


def verify_baseline_schema(database_url: str) -> str:
    """
    Inspect target database and return its migration state:
    - 'fresh': no SiteSense tables exist yet (can run `upgrade head` directly).
    - 'legacy_baseline': all 5 baseline tables match expected schema and `alembic_version` is absent (safe to stamp `0001_baseline` then `upgrade head`).
    - 'alembic_managed': `alembic_version` table already exists (run `upgrade head` directly).
    Raises RuntimeError if partial/corrupted schema is detected.
    """
    eng = create_configured_engine(database_url)
    try:
        insp = inspect(eng)
        existing_tables = set(insp.get_table_names())

        if "alembic_version" in existing_tables:
            return "alembic_managed"

        if not existing_tables:
            return "fresh"

        missing_tables = set(BASELINE_REQUIRED_COLUMNS.keys()) - existing_tables
        if missing_tables:
            raise RuntimeError(
                f"Database has unexpected partial schema; missing baseline tables: {sorted(missing_tables)}"
            )

        for table_name, required_cols in BASELINE_REQUIRED_COLUMNS.items():
            actual_cols = {c["name"] for c in insp.get_columns(table_name)}
            missing_cols = required_cols - actual_cols
            if missing_cols:
                raise RuntimeError(
                    f"Table '{table_name}' does not match baseline schema; missing columns: {sorted(missing_cols)}"
                )

        return "legacy_baseline"
    finally:
        eng.dispose()


def adopt_and_upgrade(database_url: str) -> str:
    """
    Safely migrate a fresh, legacy pre-Alembic, or already Alembic-managed database to `head`.
    Returns the detected pre-migration state.
    """
    state = verify_baseline_schema(database_url)
    cfg = build_alembic_config(database_url)

    if state == "legacy_baseline":
        command.stamp(cfg, "0001_baseline")

    command.upgrade(cfg, "head")
    return state
