"""Baseline schema matching existing pre-Alembic SiteSense SQLite tables.

Revision ID: 0001_baseline
Revises:
Create Date: 2026-12-10 10:15:00
"""
from typing import Sequence, Union
from alembic import op
import sqlalchemy as sa

revision: str = "0001_baseline"
down_revision: Union[str, Sequence[str], None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "projects",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("name", sa.String(), nullable=False),
        sa.Column("location", sa.String(), nullable=False),
        sa.Column("project_manager", sa.String(), nullable=False),
        sa.Column("planned_start", sa.String(), nullable=False),
        sa.Column("planned_completion", sa.String(), nullable=False),
        sa.Column("actual_progress", sa.Float(), nullable=False),
        sa.Column("planned_progress", sa.Float(), nullable=False),
        sa.Column("total_workforce", sa.Integer(), nullable=False),
        sa.Column("available_workforce", sa.Integer(), nullable=False),
        sa.Column("equipment_availability", sa.Float(), nullable=False),
        sa.Column("material_availability", sa.Float(), nullable=False),
        sa.Column("weather_condition", sa.String(), nullable=False),
        sa.Column("budget", sa.Float(), nullable=False),
        sa.Column("status", sa.String(), nullable=False),
        sa.Column("risk_level", sa.String(), nullable=False),
        sa.Column("created_at", sa.DateTime(), nullable=True),
        sa.Column("updated_at", sa.DateTime(), nullable=True),
        sa.PrimaryKeyConstraint("id"),
    )

    op.create_table(
        "uploaded_datasets",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("filename", sa.String(), nullable=False),
        sa.Column("total_records", sa.Integer(), nullable=False),
        sa.Column("imported_records", sa.Integer(), nullable=False),
        sa.Column("rejected_records", sa.Integer(), nullable=False),
        sa.Column("status", sa.String(), nullable=False),
        sa.Column("created_at", sa.DateTime(), nullable=True),
        sa.PrimaryKeyConstraint("id"),
    )

    op.create_table(
        "prediction_history",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("project_id", sa.Integer(), nullable=False),
        sa.Column("predicted_delay_days", sa.Float(), nullable=False),
        sa.Column("risk_category", sa.String(), nullable=False),
        sa.Column("confidence", sa.String(), nullable=False),
        sa.Column("shap_values_json", sa.Text(), nullable=True),
        sa.Column("recommendations_json", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(), nullable=True),
        sa.ForeignKeyConstraint(["project_id"], ["projects.id"]),
        sa.PrimaryKeyConstraint("id"),
    )

    op.create_table(
        "simulation_history",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("project_id", sa.Integer(), nullable=False),
        sa.Column("original_delay", sa.Float(), nullable=False),
        sa.Column("simulated_delay", sa.Float(), nullable=False),
        sa.Column("original_risk", sa.String(), nullable=False),
        sa.Column("simulated_risk", sa.String(), nullable=False),
        sa.Column("simulation_params_json", sa.Text(), nullable=False),
        sa.Column("created_at", sa.DateTime(), nullable=True),
        sa.ForeignKeyConstraint(["project_id"], ["projects.id"]),
        sa.PrimaryKeyConstraint("id"),
    )

    op.create_table(
        "imported_records",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("dataset_id", sa.Integer(), nullable=False),
        sa.Column("project_name", sa.String(), nullable=False),
        sa.Column("location", sa.String(), nullable=True),
        sa.Column("planned_progress", sa.Float(), nullable=True),
        sa.Column("actual_progress", sa.Float(), nullable=True),
        sa.Column("workforce_total", sa.Integer(), nullable=True),
        sa.Column("workforce_available", sa.Integer(), nullable=True),
        sa.Column("equipment_availability", sa.Float(), nullable=True),
        sa.Column("material_availability", sa.Float(), nullable=True),
        sa.Column("weather_condition", sa.String(), nullable=True),
        sa.Column("delay_days", sa.Float(), nullable=True),
        sa.Column("imported_at", sa.DateTime(), nullable=True),
        sa.ForeignKeyConstraint(["dataset_id"], ["uploaded_datasets.id"]),
        sa.PrimaryKeyConstraint("id"),
    )


def downgrade() -> None:
    op.drop_table("imported_records")
    op.drop_table("simulation_history")
    op.drop_table("prediction_history")
    op.drop_table("uploaded_datasets")
    op.drop_table("projects")
