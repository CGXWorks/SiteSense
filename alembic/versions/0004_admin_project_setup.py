"""Milestone 1.3: Admin Project Setup, Working Calendar, Baseline & Activity Schedule extensions.

Revision ID: 0004_admin_project_setup
Revises: 0003_identity_auth
Create Date: 2026-12-15 09:50:00
"""
from typing import Sequence, Union
from alembic import op
import sqlalchemy as sa

revision: str = "0004_admin_project_setup"
down_revision: Union[str, Sequence[str], None] = "0003_identity_auth"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def _table_meta(bind, table_name: str, offline: bool):
    if offline:
        return set(), set(), set(), set()
    insp = sa.inspect(bind)
    return (
        {c["name"] for c in insp.get_columns(table_name)},
        {fk.get("name") for fk in insp.get_foreign_keys(table_name)},
        {uq.get("name") for uq in insp.get_unique_constraints(table_name)},
        {idx["name"] for idx in insp.get_indexes(table_name)},
    )


def upgrade() -> None:
    from alembic import context as alembic_context

    offline = alembic_context.is_offline_mode()
    bind = op.get_bind()

    # 1. Extend projects: optional metadata + org-scoped unique project_code
    p_cols, _, p_uqs, p_idxs = _table_meta(bind, "projects", offline)
    with op.batch_alter_table("projects", schema=None) as batch_op:
        if "description" not in p_cols:
            batch_op.add_column(sa.Column("description", sa.Text(), nullable=True))
        if "site_address" not in p_cols:
            batch_op.add_column(sa.Column("site_address", sa.String(length=255), nullable=True))
        if "reference_number" not in p_cols:
            batch_op.add_column(sa.Column("reference_number", sa.String(length=100), nullable=True))

        # Replace global unique ix_projects_project_code with non-unique index + per-org unique constraint
        if not offline and "ix_projects_project_code" in p_idxs:
            batch_op.drop_index("ix_projects_project_code")
        elif offline:
            batch_op.drop_index("ix_projects_project_code")

        if "uq_org_project_code" not in p_uqs:
            batch_op.create_unique_constraint("uq_org_project_code", ["organization_id", "project_code"])
        batch_op.create_index("ix_projects_project_code", ["project_code"], unique=False)

    # 2. Extend project_baselines: working_calendar_id + approval_status
    pb_cols, pb_fks, _, pb_idxs = _table_meta(bind, "project_baselines", offline)
    with op.batch_alter_table("project_baselines", schema=None) as batch_op:
        if "working_calendar_id" not in pb_cols:
            batch_op.add_column(sa.Column("working_calendar_id", sa.Integer(), nullable=True))
        if "approval_status" not in pb_cols:
            batch_op.add_column(
                sa.Column("approval_status", sa.String(length=32), server_default="APPROVED", nullable=False)
            )
        if "fk_pb_working_calendar" not in pb_fks:
            batch_op.create_foreign_key(
                "fk_pb_working_calendar",
                "working_calendars",
                ["working_calendar_id"],
                ["id"],
                ondelete="SET NULL",
            )
        if "ix_project_baselines_working_calendar_id" not in pb_idxs:
            batch_op.create_index("ix_project_baselines_working_calendar_id", ["working_calendar_id"], unique=False)

    # 3. Extend activities: zone_label, sort_order, status
    act_cols, _, _, _ = _table_meta(bind, "activities", offline)
    with op.batch_alter_table("activities", schema=None) as batch_op:
        if "zone_label" not in act_cols:
            batch_op.add_column(sa.Column("zone_label", sa.String(length=100), nullable=True))
        if "sort_order" not in act_cols:
            batch_op.add_column(sa.Column("sort_order", sa.Integer(), server_default="0", nullable=False))
        if "status" not in act_cols:
            batch_op.add_column(sa.Column("status", sa.String(length=32), server_default="Planned", nullable=False))

    # 4. Extend activity_dependencies: override_reason
    dep_cols, _, _, _ = _table_meta(bind, "activity_dependencies", offline)
    with op.batch_alter_table("activity_dependencies", schema=None) as batch_op:
        if "override_reason" not in dep_cols:
            batch_op.add_column(sa.Column("override_reason", sa.Text(), nullable=True))

    # 5. Extend prediction_history: optional project_baseline_id provenance link
    ph_cols, ph_fks, _, ph_idxs = _table_meta(bind, "prediction_history", offline)
    with op.batch_alter_table("prediction_history", schema=None) as batch_op:
        if "project_baseline_id" not in ph_cols:
            batch_op.add_column(sa.Column("project_baseline_id", sa.Integer(), nullable=True))
        if "fk_pred_hist_baseline" not in ph_fks:
            batch_op.create_foreign_key(
                "fk_pred_hist_baseline",
                "project_baselines",
                ["project_baseline_id"],
                ["id"],
                ondelete="SET NULL",
            )
        if "ix_prediction_history_project_baseline_id" not in ph_idxs:
            batch_op.create_index("ix_prediction_history_project_baseline_id", ["project_baseline_id"], unique=False)


def downgrade() -> None:
    from alembic import context as alembic_context

    offline = alembic_context.is_offline_mode()
    bind = op.get_bind()

    ph_cols, ph_fks, _, ph_idxs = _table_meta(bind, "prediction_history", offline)
    with op.batch_alter_table("prediction_history", schema=None) as batch_op:
        if offline or "ix_prediction_history_project_baseline_id" in ph_idxs:
            batch_op.drop_index("ix_prediction_history_project_baseline_id")
        if offline or "fk_pred_hist_baseline" in ph_fks:
            batch_op.drop_constraint("fk_pred_hist_baseline", type_="foreignkey")
        if offline or "project_baseline_id" in ph_cols:
            batch_op.drop_column("project_baseline_id")

    dep_cols, _, _, _ = _table_meta(bind, "activity_dependencies", offline)
    if offline or "override_reason" in dep_cols:
        with op.batch_alter_table("activity_dependencies", schema=None) as batch_op:
            batch_op.drop_column("override_reason")

    act_cols, _, _, _ = _table_meta(bind, "activities", offline)
    with op.batch_alter_table("activities", schema=None) as batch_op:
        if offline or "status" in act_cols:
            batch_op.drop_column("status")
        if offline or "sort_order" in act_cols:
            batch_op.drop_column("sort_order")
        if offline or "zone_label" in act_cols:
            batch_op.drop_column("zone_label")

    pb_cols, pb_fks, _, pb_idxs = _table_meta(bind, "project_baselines", offline)
    with op.batch_alter_table("project_baselines", schema=None) as batch_op:
        if offline or "ix_project_baselines_working_calendar_id" in pb_idxs:
            batch_op.drop_index("ix_project_baselines_working_calendar_id")
        if offline or "fk_pb_working_calendar" in pb_fks:
            batch_op.drop_constraint("fk_pb_working_calendar", type_="foreignkey")
        if offline or "approval_status" in pb_cols:
            batch_op.drop_column("approval_status")
        if offline or "working_calendar_id" in pb_cols:
            batch_op.drop_column("working_calendar_id")

    p_cols, _, p_uqs, p_idxs = _table_meta(bind, "projects", offline)
    with op.batch_alter_table("projects", schema=None) as batch_op:
        if offline or "ix_projects_project_code" in p_idxs:
            batch_op.drop_index("ix_projects_project_code")
        if offline or "uq_org_project_code" in p_uqs:
            batch_op.drop_constraint("uq_org_project_code", type_="unique")
        batch_op.create_index("ix_projects_project_code", ["project_code"], unique=True)
        if offline or "reference_number" in p_cols:
            batch_op.drop_column("reference_number")
        if offline or "site_address" in p_cols:
            batch_op.drop_column("site_address")
        if offline or "description" in p_cols:
            batch_op.drop_column("description")
