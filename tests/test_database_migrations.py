"""
Milestone 1.1 Database Foundation, Portability, and Alembic Migration Tests.
All schema and downgrade tests execute exclusively against isolated temporary databases.
"""
import io
import os
import shutil
import sqlite3
from datetime import date
from decimal import Decimal
from pathlib import Path

import pytest
from alembic import command
from sqlalchemy import inspect, text
from sqlalchemy.dialects import postgresql
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import sessionmaker
from sqlalchemy.schema import CreateTable

from backend.config import get_database_url, normalize_database_url
from backend.database import Base, create_configured_engine, create_tables
from backend.db_migrations import adopt_and_upgrade, build_alembic_config, verify_baseline_schema
from backend.models_db import (
    Activity,
    ActivityBaselineVersion,
    ActivityDependency,
    AuditEvent,
    Organization,
    PredictionHistory,
    Project,
    ProjectAssignment,
    ProjectBaseline,
    SimulationHistory,
    User,
    WorkingCalendar,
)
from backend.services.dependency_validation import CircularDependencyError, validate_and_create_dependency

REPO_ROOT = Path(__file__).resolve().parent.parent
BACKUP_DB = REPO_ROOT / "backups" / "sitesense_pre_m1_1_20261210.db"


def _sqlite_url(path: Path) -> str:
    return f"sqlite:///{path.resolve().as_posix()}"


# 1. Fresh database creation via SQLAlchemy metadata
def test_fresh_database_creation(tmp_path):
    db_file = tmp_path / "fresh_metadata.db"
    eng = create_configured_engine(_sqlite_url(db_file))
    try:
        create_tables(eng)
        tables = set(inspect(eng).get_table_names())
        expected = {
            "organizations", "users", "project_assignments", "working_calendars",
            "projects", "project_baselines", "activities", "activity_dependencies",
            "activity_baseline_versions", "audit_events",
            "prediction_history", "simulation_history", "uploaded_datasets", "imported_records",
        }
        assert expected.issubset(tables)
    finally:
        eng.dispose()


# 2. Full Alembic upgrade & disposable downgrade on fresh SQLite DB
def test_alembic_upgrade_and_downgrade_on_fresh_db(tmp_path):
    db_file = tmp_path / "fresh_alembic.db"
    url = _sqlite_url(db_file)
    assert verify_baseline_schema(url) == "fresh"

    state = adopt_and_upgrade(url)
    assert state == "fresh"

    eng = create_configured_engine(url)
    try:
        tables = set(inspect(eng).get_table_names())
        assert "alembic_version" in tables
        assert "activities" in tables
        assert "project_baselines" in tables
        assert "audit_events" in tables
    finally:
        eng.dispose()

    # Verify downgrade to 0001_baseline and back to head on disposable DB
    cfg = build_alembic_config(url)
    command.downgrade(cfg, "0001_baseline")
    eng_down = create_configured_engine(url)
    try:
        tables_down = set(inspect(eng_down).get_table_names())
        assert "projects" in tables_down
        assert "organizations" not in tables_down
        assert "activities" not in tables_down
    finally:
        eng_down.dispose()

    command.upgrade(cfg, "head")


# 3, 4, 5, 6. Migration of existing pre-Alembic database COPY with full data preservation
def test_migrate_existing_database_copy_preserves_all_data(tmp_path):
    assert BACKUP_DB.exists(), f"Pre-M1.1 backup missing at {BACKUP_DB}"
    copy_db = tmp_path / "sitesense_copy.db"
    shutil.copy2(BACKUP_DB, copy_db)

    # Capture original baseline counts and IDs before migration
    src_conn = sqlite3.connect(copy_db)
    orig_counts = {
        t: src_conn.execute(f"SELECT COUNT(*) FROM {t}").fetchone()[0]
        for t in ("projects", "prediction_history", "simulation_history", "uploaded_datasets", "imported_records")
    }
    orig_proj_ids = [r[0] for r in src_conn.execute("SELECT id FROM projects ORDER BY id").fetchall()]
    orig_pred_ids = [r[0] for r in src_conn.execute("SELECT id FROM prediction_history ORDER BY id").fetchall()]
    orig_sim_ids = [r[0] for r in src_conn.execute("SELECT id FROM simulation_history ORDER BY id").fetchall()]
    orig_proj_budgets = dict(src_conn.execute("SELECT id, budget FROM projects").fetchall())
    src_conn.close()

    url = _sqlite_url(copy_db)
    assert verify_baseline_schema(url) == "legacy_baseline"

    pre_state = adopt_and_upgrade(url)
    assert pre_state == "legacy_baseline"
    assert verify_baseline_schema(url) == "alembic_managed"

    eng = create_configured_engine(url)
    try:
        with eng.connect() as conn:
            for tbl, expected_cnt in orig_counts.items():
                actual_cnt = conn.execute(text(f"SELECT COUNT(*) FROM {tbl}")).scalar()
                assert actual_cnt == expected_cnt, f"Row count mismatch for {tbl}"

            new_proj_ids = [r[0] for r in conn.execute(text("SELECT id FROM projects ORDER BY id")).fetchall()]
            new_pred_ids = [r[0] for r in conn.execute(text("SELECT id FROM prediction_history ORDER BY id")).fetchall()]
            new_sim_ids = [r[0] for r in conn.execute(text("SELECT id FROM simulation_history ORDER BY id")).fetchall()]
            assert new_proj_ids == orig_proj_ids
            assert new_pred_ids == orig_pred_ids
            assert new_sim_ids == orig_sim_ids

            # Verify backfill populated approved_budget_amount and defaults
            rows = conn.execute(
                text("SELECT id, approved_budget_amount, currency_code, timezone FROM projects")
            ).fetchall()
            for pid, app_budget, curr, tz in rows:
                assert Decimal(str(app_budget)) == Decimal(str(orig_proj_budgets[pid])).quantize(Decimal("0.01"))
                assert curr == "INR"
                assert tz == "Asia/Kolkata"
    finally:
        eng.dispose()


# 7, 8, 9, 10, 11. New entities, relationships, circular dependency prevention, FK integrity, Decimal precision
def test_relational_entities_constraints_and_decimal_precision(tmp_path):
    db_file = tmp_path / "domain_entities.db"
    url = _sqlite_url(db_file)
    adopt_and_upgrade(url)

    eng = create_configured_engine(url)
    SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=eng)
    db = SessionLocal()
    try:
        org = Organization(name="BuildCorp India", slug="buildcorp-india", default_currency="INR", default_timezone="Asia/Kolkata")
        db.add(org)
        db.flush()

        admin = User(organization_id=org.id, email="admin@buildcorp.example", full_name="Asha Admin", role="ADMIN")
        pm = User(organization_id=org.id, email="pm@buildcorp.example", full_name="Vikram PM", role="PROJECT_MANAGER")
        db.add_all([admin, pm])
        db.flush()

        cal = WorkingCalendar(
            organization_id=org.id,
            name="6-Day Standard Calendar",
            timezone="Asia/Kolkata",
            workdays_per_week=6,
            work_hours_per_day=Decimal("8.50"),
            is_default=True,
        )
        db.add(cal)
        db.flush()

        exact_budget = Decimal("123456789.45")
        proj = Project(
            organization_id=org.id,
            working_calendar_id=cal.id,
            created_by=admin.id,
            project_code="BC-2026-001",
            project_type="Commercial",
            name="Cyber Park Phase 2",
            location="Bengaluru",
            project_manager=pm.full_name,
            planned_start="2026-01-01",
            planned_completion="2026-12-31",
            actual_progress=0.0,
            planned_progress=0.0,
            total_workforce=100,
            available_workforce=100,
            equipment_availability=100.0,
            material_availability=100.0,
            weather_condition="Good",
            budget=float(exact_budget),
            approved_budget_amount=exact_budget,
            currency_code="INR",
            timezone="Asia/Kolkata",
            status="Active",
            lifecycle_status="Active",
            risk_level="Low",
        )
        db.add(proj)
        db.flush()

        assign = ProjectAssignment(project_id=proj.id, user_id=pm.id, assignment_role="PROJECT_MANAGER")
        baseline = ProjectBaseline(
            project_id=proj.id,
            version=1,
            effective_from=date(2026, 1, 1),
            approved_by=admin.id,
            reason="Initial approved baseline",
            planned_start_date=date(2026, 1, 1),
            planned_completion_date=date(2026, 12, 31),
            budget_amount=exact_budget,
            currency_code="INR",
            is_current=True,
        )
        db.add_all([assign, baseline])
        db.flush()

        act1 = Activity(
            project_id=proj.id,
            activity_code="ACT-EXC-01",
            name="Foundation Excavation",
            block_zone="Tower A",
            floor_label="Basement 1",
            activity_type="EARTHWORK",
            planned_total_quantity=Decimal("1250.5000"),
            unit_code="m3",
            budget_amount=Decimal("2500000.75"),
            currency_code="INR",
            baseline_start=date(2026, 1, 1),
            baseline_finish=date(2026, 2, 15),
        )
        act2 = Activity(
            project_id=proj.id,
            activity_code="ACT-PCC-02",
            name="PCC & Footing Concrete",
            block_zone="Tower A",
            floor_label="Basement 1",
            activity_type="CONCRETE",
            planned_total_quantity=Decimal("420.2500"),
            unit_code="m3",
            budget_amount=Decimal("4100000.50"),
            currency_code="INR",
            baseline_start=date(2026, 2, 16),
            baseline_finish=date(2026, 4, 1),
        )
        act3 = Activity(
            project_id=proj.id,
            activity_code="ACT-COL-03",
            name="Column Reinforcement",
            block_zone="Tower A",
            floor_label="Ground Floor",
            activity_type="STEEL",
            planned_total_quantity=Decimal("85.1250"),
            unit_code="tonnes",
            budget_amount=Decimal("6200000.00"),
            currency_code="INR",
            baseline_start=date(2026, 4, 2),
            baseline_finish=date(2026, 5, 15),
        )
        db.add_all([act1, act2, act3])
        db.flush()

        abv1 = ActivityBaselineVersion(
            activity_id=act1.id,
            project_baseline_id=baseline.id,
            planned_total_quantity=act1.planned_total_quantity,
            unit_code=act1.unit_code,
            baseline_start=act1.baseline_start,
            baseline_finish=act1.baseline_finish,
            budget_amount=act1.budget_amount,
            weight=Decimal("0.2000"),
        )
        audit = AuditEvent(
            actor_id=admin.id,
            entity_type="project",
            entity_id=str(proj.id),
            action="BASELINE_CREATED",
            after_json='{"version": 1}',
        )
        db.add_all([abv1, audit])

        # Valid chain: act1 -> act2 -> act3
        validate_and_create_dependency(db, proj.id, act1.id, act2.id, "FS", 0)
        validate_and_create_dependency(db, proj.id, act2.id, act3.id, "FS", 1)
        db.commit()

        # Verify Decimal precision round-trip
        db.expire_all()
        reloaded_proj = db.query(Project).filter_by(id=proj.id).one()
        assert isinstance(reloaded_proj.approved_budget_amount, Decimal)
        assert reloaded_proj.approved_budget_amount == exact_budget
        assert len(reloaded_proj.assignments) == 1
        assert reloaded_proj.assignments[0].user.email == "pm@buildcorp.example"
        assert len(reloaded_proj.activities) == 3

        # Circular dependency check: act3 -> act1 must fail
        with pytest.raises(CircularDependencyError):
            validate_and_create_dependency(db, proj.id, act3.id, act1.id, "FS", 0)

        # Self-loop check
        with pytest.raises(CircularDependencyError):
            validate_and_create_dependency(db, proj.id, act1.id, act1.id, "FS", 0)

        # Foreign-key integrity test: orphaned PredictionHistory must raise IntegrityError
        bad_pred = PredictionHistory(
            project_id=999999,
            predicted_delay_days=2.0,
            risk_category="Medium",
            confidence="Medium",
        )
        db.add(bad_pred)
        with pytest.raises(IntegrityError):
            db.commit()
        db.rollback()
    finally:
        db.close()
        eng.dispose()


# 12. Environment variable configuration & URL normalization
def test_environment_variable_database_configuration(monkeypatch, tmp_path):
    custom_db = tmp_path / "env_override.db"
    monkeypatch.setenv("DATABASE_URL", f"sqlite:///{custom_db.as_posix()}")
    resolved = get_database_url()
    assert resolved.endswith("env_override.db")

    pg_norm = normalize_database_url("postgres://user:pass@db.example:5432/sitesense")
    assert pg_norm == "postgresql+psycopg://user:pass@db.example:5432/sitesense"


# 13. PostgreSQL dialect DDL & Alembic offline SQL compatibility (without live PG server)
def test_postgresql_dialect_ddl_and_alembic_offline_sql():
    pg_dialect = postgresql.dialect()
    for table in Base.metadata.sorted_tables:
        ddl = str(CreateTable(table).compile(dialect=pg_dialect))
        assert f"CREATE TABLE {table.name}" in ddl

    # Verify numeric precision compiles to NUMERIC(18, 2) on PostgreSQL
    proj_ddl = str(CreateTable(Project.__table__).compile(dialect=pg_dialect))
    assert "NUMERIC(18, 2)" in proj_ddl

    # Verify Alembic offline SQL generation for PostgreSQL dialect
    buf = io.StringIO()
    cfg = build_alembic_config("postgresql+psycopg://user:pass@localhost:5432/sitesense")
    cfg.output_buffer = buf
    command.upgrade(cfg, "head", sql=True)
    pg_sql = buf.getvalue()
    assert "CREATE TABLE organizations" in pg_sql
    assert "CREATE TABLE activities" in pg_sql
    assert "ADD COLUMN approved_budget_amount NUMERIC(18, 2)" in pg_sql
