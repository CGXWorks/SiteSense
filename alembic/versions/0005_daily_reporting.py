"""Milestone 2: Daily Construction Progress Reporting & Expense Capture tables.

Revision ID: 0005_daily_reporting
Revises: 0004_admin_project_setup
Create Date: 2026-12-15 10:35:00
"""
from typing import Sequence, Union
from alembic import op
import sqlalchemy as sa

revision: str = "0005_daily_reporting"
down_revision: Union[str, Sequence[str], None] = "0004_admin_project_setup"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def _ensure_index(insp, table_name: str, index_name: str, columns: list[str], unique: bool = False) -> None:
    if insp is not None:
        existing = {idx["name"] for idx in insp.get_indexes(table_name)}
        if index_name in existing:
            return
    op.create_index(index_name, table_name, columns, unique=unique)


def upgrade() -> None:
    from alembic import context as alembic_context

    offline = alembic_context.is_offline_mode()
    bind = op.get_bind()
    existing_tables = set() if offline else set(sa.inspect(bind).get_table_names())

    # 1. daily_reports
    if "daily_reports" not in existing_tables:
        op.create_table(
            "daily_reports",
            sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
            sa.Column("project_id", sa.Integer(), nullable=False),
            sa.Column("report_date", sa.Date(), nullable=False),
            sa.Column("submitted_by_user_id", sa.Integer(), nullable=True),
            sa.Column("status", sa.String(length=32), server_default="DRAFT", nullable=False),
            sa.Column("version", sa.Integer(), server_default="1", nullable=False),
            sa.Column("general_remarks", sa.Text(), nullable=True),
            sa.Column("no_work_performed", sa.Boolean(), server_default=sa.false(), nullable=False),
            sa.Column("no_work_reason", sa.Text(), nullable=True),
            sa.Column("weather_condition", sa.String(length=64), nullable=True),
            sa.Column("rainfall_mm", sa.Numeric(precision=8, scale=2), nullable=True),
            sa.Column("weather_stoppage_hours", sa.Numeric(precision=6, scale=2), nullable=True),
            sa.Column("submitted_at", sa.DateTime(timezone=True), nullable=True),
            sa.Column("reviewed_by_user_id", sa.Integer(), nullable=True),
            sa.Column("reviewed_at", sa.DateTime(timezone=True), nullable=True),
            sa.Column("review_note", sa.Text(), nullable=True),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
            sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
            sa.CheckConstraint(
                "status IN ('DRAFT', 'SUBMITTED', 'REVIEWED', 'RETURNED')",
                name="ck_daily_report_status",
            ),
            sa.CheckConstraint("rainfall_mm IS NULL OR rainfall_mm >= 0", name="ck_daily_report_rainfall_nonneg"),
            sa.CheckConstraint(
                "weather_stoppage_hours IS NULL OR (weather_stoppage_hours >= 0 AND weather_stoppage_hours <= 24)",
                name="ck_daily_report_stoppage_range",
            ),
            sa.CheckConstraint("version >= 1", name="ck_daily_report_version_pos"),
            sa.ForeignKeyConstraint(["project_id"], ["projects.id"], name="fk_dr_project", ondelete="CASCADE"),
            sa.ForeignKeyConstraint(["submitted_by_user_id"], ["users.id"], name="fk_dr_submitted_by", ondelete="SET NULL"),
            sa.ForeignKeyConstraint(["reviewed_by_user_id"], ["users.id"], name="fk_dr_reviewed_by", ondelete="SET NULL"),
            sa.PrimaryKeyConstraint("id"),
            sa.UniqueConstraint("project_id", "report_date", name="uq_daily_report_project_date"),
        )
    insp = None if offline else sa.inspect(bind)
    _ensure_index(insp, "daily_reports", "ix_daily_reports_project_id", ["project_id"])
    _ensure_index(insp, "daily_reports", "ix_daily_reports_submitted_by_user_id", ["submitted_by_user_id"])
    _ensure_index(insp, "daily_reports", "ix_daily_reports_project_date", ["project_id", "report_date"])
    _ensure_index(insp, "daily_reports", "ix_daily_reports_status", ["status"])

    # 2. daily_activity_progress
    if "daily_activity_progress" not in existing_tables:
        op.create_table(
            "daily_activity_progress",
            sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
            sa.Column("daily_report_id", sa.Integer(), nullable=False),
            sa.Column("activity_id", sa.Integer(), nullable=False),
            sa.Column("completed_quantity_today", sa.Numeric(precision=18, scale=4), nullable=False),
            sa.Column("unit_code_snapshot", sa.String(length=32), nullable=False),
            sa.Column("work_hours", sa.Numeric(precision=6, scale=2), nullable=True),
            sa.Column("remarks", sa.Text(), nullable=True),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
            sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
            sa.CheckConstraint("completed_quantity_today >= 0", name="ck_dap_qty_nonneg"),
            sa.CheckConstraint(
                "work_hours IS NULL OR (work_hours >= 0 AND work_hours <= 24)",
                name="ck_dap_hours_range",
            ),
            sa.ForeignKeyConstraint(["daily_report_id"], ["daily_reports.id"], name="fk_dap_report", ondelete="CASCADE"),
            sa.ForeignKeyConstraint(["activity_id"], ["activities.id"], name="fk_dap_activity", ondelete="CASCADE"),
            sa.PrimaryKeyConstraint("id"),
            sa.UniqueConstraint("daily_report_id", "activity_id", name="uq_daily_activity_once_per_report"),
        )
    insp = None if offline else sa.inspect(bind)
    _ensure_index(insp, "daily_activity_progress", "ix_daily_activity_progress_daily_report_id", ["daily_report_id"])
    _ensure_index(insp, "daily_activity_progress", "ix_daily_activity_progress_activity_id", ["activity_id"])

    # 3. workforce_observations
    if "workforce_observations" not in existing_tables:
        op.create_table(
            "workforce_observations",
            sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
            sa.Column("daily_report_id", sa.Integer(), nullable=False),
            sa.Column("workers_present", sa.Integer(), nullable=False),
            sa.Column("skilled_workers_present", sa.Integer(), nullable=True),
            sa.Column("unskilled_workers_present", sa.Integer(), nullable=True),
            sa.Column("actual_work_hours", sa.Numeric(precision=8, scale=2), nullable=True),
            sa.Column("overtime_hours", sa.Numeric(precision=8, scale=2), nullable=True),
            sa.Column("remarks", sa.Text(), nullable=True),
            sa.CheckConstraint("workers_present >= 0", name="ck_wo_workers_nonneg"),
            sa.CheckConstraint(
                "skilled_workers_present IS NULL OR skilled_workers_present >= 0", name="ck_wo_skilled_nonneg"
            ),
            sa.CheckConstraint(
                "unskilled_workers_present IS NULL OR unskilled_workers_present >= 0", name="ck_wo_unskilled_nonneg"
            ),
            sa.CheckConstraint("actual_work_hours IS NULL OR actual_work_hours >= 0", name="ck_wo_hours_nonneg"),
            sa.CheckConstraint("overtime_hours IS NULL OR overtime_hours >= 0", name="ck_wo_overtime_nonneg"),
            sa.ForeignKeyConstraint(["daily_report_id"], ["daily_reports.id"], name="fk_wo_report", ondelete="CASCADE"),
            sa.PrimaryKeyConstraint("id"),
            sa.UniqueConstraint("daily_report_id", name="uq_wo_daily_report"),
        )
    insp = None if offline else sa.inspect(bind)
    _ensure_index(insp, "workforce_observations", "ix_workforce_observations_daily_report_id", ["daily_report_id"], unique=True)

    # 4. equipment_observations
    if "equipment_observations" not in existing_tables:
        op.create_table(
            "equipment_observations",
            sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
            sa.Column("daily_report_id", sa.Integer(), nullable=False),
            sa.Column("equipment_type", sa.String(length=150), nullable=False),
            sa.Column("required_count", sa.Integer(), nullable=True),
            sa.Column("available_count", sa.Integer(), nullable=False),
            sa.Column("operating_hours", sa.Numeric(precision=8, scale=2), nullable=True),
            sa.Column("downtime_hours", sa.Numeric(precision=8, scale=2), nullable=True),
            sa.Column("breakdown_count", sa.Integer(), nullable=False),
            sa.Column("remarks", sa.Text(), nullable=True),
            sa.CheckConstraint("required_count IS NULL OR required_count >= 0", name="ck_eo_req_nonneg"),
            sa.CheckConstraint("available_count >= 0", name="ck_eo_avail_nonneg"),
            sa.CheckConstraint("operating_hours IS NULL OR (operating_hours >= 0 AND operating_hours <= 24)", name="ck_eo_op_hrs"),
            sa.CheckConstraint("downtime_hours IS NULL OR (downtime_hours >= 0 AND downtime_hours <= 24)", name="ck_eo_dt_hrs"),
            sa.CheckConstraint("breakdown_count >= 0", name="ck_eo_breakdown_nonneg"),
            sa.ForeignKeyConstraint(["daily_report_id"], ["daily_reports.id"], name="fk_eo_report", ondelete="CASCADE"),
            sa.PrimaryKeyConstraint("id"),
        )
    insp = None if offline else sa.inspect(bind)
    _ensure_index(insp, "equipment_observations", "ix_equipment_observations_daily_report_id", ["daily_report_id"])

    # 5. material_observations
    if "material_observations" not in existing_tables:
        op.create_table(
            "material_observations",
            sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
            sa.Column("daily_report_id", sa.Integer(), nullable=False),
            sa.Column("material_name", sa.String(length=150), nullable=False),
            sa.Column("quantity_received", sa.Numeric(precision=18, scale=4), server_default="0", nullable=False),
            sa.Column("quantity_consumed", sa.Numeric(precision=18, scale=4), server_default="0", nullable=False),
            sa.Column("closing_stock", sa.Numeric(precision=18, scale=4), nullable=True),
            sa.Column("unit_code", sa.String(length=32), nullable=False),
            sa.Column("availability_status", sa.String(length=32), server_default="SUFFICIENT", nullable=False),
            sa.Column("remarks", sa.Text(), nullable=True),
            sa.CheckConstraint("quantity_received >= 0", name="ck_mo_rec_nonneg"),
            sa.CheckConstraint("quantity_consumed >= 0", name="ck_mo_cons_nonneg"),
            sa.CheckConstraint("closing_stock IS NULL OR closing_stock >= 0", name="ck_mo_stock_nonneg"),
            sa.CheckConstraint("availability_status IN ('SUFFICIENT', 'LOW', 'SHORTAGE')", name="ck_mo_avail_status"),
            sa.ForeignKeyConstraint(["daily_report_id"], ["daily_reports.id"], name="fk_mo_report", ondelete="CASCADE"),
            sa.PrimaryKeyConstraint("id"),
        )
    insp = None if offline else sa.inspect(bind)
    _ensure_index(insp, "material_observations", "ix_material_observations_daily_report_id", ["daily_report_id"])

    # 6. delay_events
    if "delay_events" not in existing_tables:
        op.create_table(
            "delay_events",
            sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
            sa.Column("daily_report_id", sa.Integer(), nullable=False),
            sa.Column("activity_id", sa.Integer(), nullable=True),
            sa.Column("category", sa.String(length=64), nullable=False),
            sa.Column("description", sa.Text(), nullable=False),
            sa.Column("duration_hours", sa.Numeric(precision=6, scale=2), nullable=False),
            sa.Column("start_time", sa.Time(), nullable=True),
            sa.Column("end_time", sa.Time(), nullable=True),
            sa.Column("resolved", sa.Boolean(), server_default=sa.false(), nullable=False),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
            sa.CheckConstraint(
                "category IN ('WORKFORCE_SHORTAGE', 'EQUIPMENT_BREAKDOWN', 'MATERIAL_SHORTAGE', "
                "'WEATHER', 'DESIGN_CHANGE', 'APPROVAL_DELAY', 'SITE_ACCESS', 'REWORK', 'OTHER')",
                name="ck_delay_event_category",
            ),
            sa.CheckConstraint("duration_hours > 0 AND duration_hours <= 24", name="ck_delay_event_duration_pos"),
            sa.ForeignKeyConstraint(["daily_report_id"], ["daily_reports.id"], name="fk_de_report", ondelete="CASCADE"),
            sa.ForeignKeyConstraint(["activity_id"], ["activities.id"], name="fk_de_activity", ondelete="SET NULL"),
            sa.PrimaryKeyConstraint("id"),
        )
    insp = None if offline else sa.inspect(bind)
    _ensure_index(insp, "delay_events", "ix_delay_events_daily_report_id", ["daily_report_id"])
    _ensure_index(insp, "delay_events", "ix_delay_events_activity_id", ["activity_id"])

    # 7. expense_entries
    if "expense_entries" not in existing_tables:
        op.create_table(
            "expense_entries",
            sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
            sa.Column("daily_report_id", sa.Integer(), nullable=False),
            sa.Column("activity_id", sa.Integer(), nullable=True),
            sa.Column("expense_category", sa.String(length=64), nullable=False),
            sa.Column("description", sa.Text(), nullable=False),
            sa.Column("amount", sa.Numeric(precision=18, scale=2), nullable=False),
            sa.Column("currency_code", sa.String(length=3), nullable=False),
            sa.Column("vendor_name", sa.String(length=200), nullable=True),
            sa.Column("reference_number", sa.String(length=100), nullable=True),
            sa.Column("expense_date", sa.Date(), nullable=False),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
            sa.CheckConstraint(
                "expense_category IN ('LABOUR', 'MATERIALS', 'EQUIPMENT', 'SUBCONTRACTOR', 'TRANSPORTATION', 'OTHER')",
                name="ck_expense_category",
            ),
            sa.CheckConstraint("amount > 0", name="ck_expense_amount_pos"),
            sa.ForeignKeyConstraint(["daily_report_id"], ["daily_reports.id"], name="fk_ee_report", ondelete="CASCADE"),
            sa.ForeignKeyConstraint(["activity_id"], ["activities.id"], name="fk_ee_activity", ondelete="SET NULL"),
            sa.PrimaryKeyConstraint("id"),
        )
    insp = None if offline else sa.inspect(bind)
    _ensure_index(insp, "expense_entries", "ix_expense_entries_daily_report_id", ["daily_report_id"])
    _ensure_index(insp, "expense_entries", "ix_expense_entries_activity_id", ["activity_id"])


def downgrade() -> None:
    from alembic import context as alembic_context

    offline = alembic_context.is_offline_mode()
    bind = op.get_bind()
    existing_tables = set(
        ["expense_entries", "delay_events", "material_observations", "equipment_observations", "workforce_observations", "daily_activity_progress", "daily_reports"]
    ) if offline else set(sa.inspect(bind).get_table_names())

    for tbl in (
        "expense_entries",
        "delay_events",
        "material_observations",
        "equipment_observations",
        "workforce_observations",
        "daily_activity_progress",
        "daily_reports",
    ):
        if tbl in existing_tables:
            op.drop_table(tbl)
