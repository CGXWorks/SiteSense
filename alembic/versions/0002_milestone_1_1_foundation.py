"""Milestone 1.1: Organization, identity, working calendar, baseline, activity, dependency, and audit foundation.

Revision ID: 0002_m1_1_foundation
Revises: 0001_baseline
Create Date: 2026-12-10 10:16:00
"""
from typing import Sequence, Union
from alembic import op
import sqlalchemy as sa

revision: str = "0002_m1_1_foundation"
down_revision: Union[str, Sequence[str], None] = "0001_baseline"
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
    insp = None if offline else sa.inspect(bind)
    existing_tables = set() if insp is None else set(insp.get_table_names())

    # 1. Organizations
    if "organizations" not in existing_tables:
        op.create_table(
            "organizations",
            sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
            sa.Column("name", sa.String(length=200), nullable=False),
            sa.Column("slug", sa.String(length=100), nullable=False),
            sa.Column("default_currency", sa.String(length=3), server_default="INR", nullable=False),
            sa.Column("default_timezone", sa.String(length=64), server_default="Asia/Kolkata", nullable=False),
            sa.Column("is_active", sa.Boolean(), server_default=sa.true(), nullable=False),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
            sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
            sa.PrimaryKeyConstraint("id"),
        )
    _ensure_index(None if offline else sa.inspect(bind), "organizations", "ix_organizations_slug", ["slug"], unique=True)

    # 2. Users
    if "users" not in existing_tables:
        op.create_table(
            "users",
            sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
            sa.Column("organization_id", sa.Integer(), nullable=True),
            sa.Column("email", sa.String(length=255), nullable=False),
            sa.Column("full_name", sa.String(length=200), nullable=False),
            sa.Column("role", sa.String(length=32), server_default="PROJECT_MANAGER", nullable=False),
            sa.Column("is_active", sa.Boolean(), server_default=sa.true(), nullable=False),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
            sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
            sa.CheckConstraint("role IN ('ADMIN', 'PROJECT_MANAGER')", name="ck_users_role"),
            sa.ForeignKeyConstraint(["organization_id"], ["organizations.id"], name="fk_users_org", ondelete="SET NULL"),
            sa.PrimaryKeyConstraint("id"),
        )
    insp_users = None if offline else sa.inspect(bind)
    _ensure_index(insp_users, "users", "ix_users_organization_id", ["organization_id"], unique=False)
    _ensure_index(insp_users, "users", "ix_users_email", ["email"], unique=True)

    # 3. Working Calendars
    if "working_calendars" not in existing_tables:
        op.create_table(
            "working_calendars",
            sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
            sa.Column("organization_id", sa.Integer(), nullable=True),
            sa.Column("name", sa.String(length=150), nullable=False),
            sa.Column("timezone", sa.String(length=64), server_default="Asia/Kolkata", nullable=False),
            sa.Column("workdays_per_week", sa.Integer(), server_default="6", nullable=False),
            sa.Column("work_hours_per_day", sa.Numeric(precision=5, scale=2), server_default="8.00", nullable=False),
            sa.Column("weekend_days_json", sa.Text(), server_default="[6]", nullable=False),
            sa.Column("holidays_json", sa.Text(), server_default="[]", nullable=False),
            sa.Column("is_default", sa.Boolean(), server_default=sa.false(), nullable=False),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
            sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
            sa.CheckConstraint("workdays_per_week >= 1 AND workdays_per_week <= 7", name="ck_calendar_workdays_range"),
            sa.CheckConstraint("work_hours_per_day > 0 AND work_hours_per_day <= 24", name="ck_calendar_workhours_range"),
            sa.ForeignKeyConstraint(["organization_id"], ["organizations.id"], name="fk_calendars_org", ondelete="SET NULL"),
            sa.PrimaryKeyConstraint("id"),
        )
    _ensure_index(None if offline else sa.inspect(bind), "working_calendars", "ix_working_calendars_organization_id", ["organization_id"], unique=False)

    # 4. Additive extensions to existing projects table
    if offline:
        existing_proj_cols = set()
        existing_proj_fks = set()
        existing_proj_cks = set()
        existing_proj_idxs = set()
    else:
        insp_proj = sa.inspect(bind)
        existing_proj_cols = {c["name"] for c in insp_proj.get_columns("projects")}
        existing_proj_fks = {fk.get("name") for fk in insp_proj.get_foreign_keys("projects")}
        existing_proj_cks = {ck.get("name") for ck in insp_proj.get_check_constraints("projects")}
        existing_proj_idxs = {idx["name"] for idx in insp_proj.get_indexes("projects")}

    with op.batch_alter_table("projects", schema=None) as batch_op:
        if "organization_id" not in existing_proj_cols:
            batch_op.add_column(sa.Column("organization_id", sa.Integer(), nullable=True))
        if "working_calendar_id" not in existing_proj_cols:
            batch_op.add_column(sa.Column("working_calendar_id", sa.Integer(), nullable=True))
        if "created_by" not in existing_proj_cols:
            batch_op.add_column(sa.Column("created_by", sa.Integer(), nullable=True))
        if "project_code" not in existing_proj_cols:
            batch_op.add_column(sa.Column("project_code", sa.String(length=64), nullable=True))
        if "project_type" not in existing_proj_cols:
            batch_op.add_column(sa.Column("project_type", sa.String(length=64), nullable=True))
        if "timezone" not in existing_proj_cols:
            batch_op.add_column(sa.Column("timezone", sa.String(length=64), server_default="Asia/Kolkata", nullable=False))
        if "currency_code" not in existing_proj_cols:
            batch_op.add_column(sa.Column("currency_code", sa.String(length=3), server_default="INR", nullable=False))
        if "approved_budget_amount" not in existing_proj_cols:
            batch_op.add_column(sa.Column("approved_budget_amount", sa.Numeric(precision=18, scale=2), nullable=True))
        if "lifecycle_status" not in existing_proj_cols:
            batch_op.add_column(sa.Column("lifecycle_status", sa.String(length=32), server_default="Active", nullable=False))

        if "fk_projects_organization_id" not in existing_proj_fks:
            batch_op.create_foreign_key(
                "fk_projects_organization_id", "organizations", ["organization_id"], ["id"], ondelete="SET NULL"
            )
        if "fk_projects_working_calendar_id" not in existing_proj_fks:
            batch_op.create_foreign_key(
                "fk_projects_working_calendar_id", "working_calendars", ["working_calendar_id"], ["id"], ondelete="SET NULL"
            )
        if "fk_projects_created_by" not in existing_proj_fks:
            batch_op.create_foreign_key(
                "fk_projects_created_by", "users", ["created_by"], ["id"], ondelete="SET NULL"
            )
        if "ck_projects_approved_budget_nonneg" not in existing_proj_cks:
            batch_op.create_check_constraint(
                "ck_projects_approved_budget_nonneg",
                "approved_budget_amount IS NULL OR approved_budget_amount >= 0",
            )
        if "ix_projects_organization_id" not in existing_proj_idxs:
            batch_op.create_index("ix_projects_organization_id", ["organization_id"], unique=False)
        if "ix_projects_working_calendar_id" not in existing_proj_idxs:
            batch_op.create_index("ix_projects_working_calendar_id", ["working_calendar_id"], unique=False)
        if "ix_projects_created_by" not in existing_proj_idxs:
            batch_op.create_index("ix_projects_created_by", ["created_by"], unique=False)
        if "ix_projects_project_code" not in existing_proj_idxs:
            batch_op.create_index("ix_projects_project_code", ["project_code"], unique=True)

    # Backfill Decimal approved_budget_amount & lifecycle_status for pre-existing rows
    op.execute(
        sa.text(
            "UPDATE projects SET approved_budget_amount = CAST(budget AS NUMERIC(18, 2)) "
            "WHERE approved_budget_amount IS NULL AND budget IS NOT NULL"
        )
    )
    op.execute(
        sa.text(
            "UPDATE projects SET lifecycle_status = CASE WHEN status = 'At Risk' THEN 'Active' ELSE status END"
        )
    )

    # 5. Project Assignments
    if "project_assignments" not in existing_tables:
        op.create_table(
            "project_assignments",
            sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
            sa.Column("project_id", sa.Integer(), nullable=False),
            sa.Column("user_id", sa.Integer(), nullable=False),
            sa.Column("assignment_role", sa.String(length=32), server_default="PROJECT_MANAGER", nullable=False),
            sa.Column("assigned_at", sa.DateTime(timezone=True), nullable=False),
            sa.Column("ended_at", sa.DateTime(timezone=True), nullable=True),
            sa.Column("is_active", sa.Boolean(), server_default=sa.true(), nullable=False),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
            sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
            sa.CheckConstraint("assignment_role IN ('ADMIN', 'PROJECT_MANAGER', 'VIEWER')", name="ck_assignment_role"),
            sa.ForeignKeyConstraint(["project_id"], ["projects.id"], name="fk_pa_project", ondelete="CASCADE"),
            sa.ForeignKeyConstraint(["user_id"], ["users.id"], name="fk_pa_user", ondelete="CASCADE"),
            sa.PrimaryKeyConstraint("id"),
            sa.UniqueConstraint("project_id", "user_id", "assignment_role", name="uq_project_user_assignment_role"),
        )
    insp_pa = None if offline else sa.inspect(bind)
    _ensure_index(insp_pa, "project_assignments", "ix_project_assignments_project_id", ["project_id"])
    _ensure_index(insp_pa, "project_assignments", "ix_project_assignments_user_id", ["user_id"])
    _ensure_index(insp_pa, "project_assignments", "ix_project_assignments_project_active", ["project_id", "is_active"])

    # 6. Project Baselines
    if "project_baselines" not in existing_tables:
        op.create_table(
            "project_baselines",
            sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
            sa.Column("project_id", sa.Integer(), nullable=False),
            sa.Column("version", sa.Integer(), nullable=False),
            sa.Column("effective_from", sa.Date(), nullable=False),
            sa.Column("approved_at", sa.DateTime(timezone=True), nullable=True),
            sa.Column("approved_by", sa.Integer(), nullable=True),
            sa.Column("reason", sa.Text(), nullable=True),
            sa.Column("planned_start_date", sa.Date(), nullable=False),
            sa.Column("planned_completion_date", sa.Date(), nullable=False),
            sa.Column("budget_amount", sa.Numeric(precision=18, scale=2), nullable=False),
            sa.Column("currency_code", sa.String(length=3), server_default="INR", nullable=False),
            sa.Column("is_current", sa.Boolean(), server_default=sa.true(), nullable=False),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
            sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
            sa.CheckConstraint("version >= 1", name="ck_project_baseline_version_pos"),
            sa.CheckConstraint("budget_amount >= 0", name="ck_project_baseline_budget_nonneg"),
            sa.CheckConstraint("planned_completion_date >= planned_start_date", name="ck_project_baseline_dates"),
            sa.ForeignKeyConstraint(["approved_by"], ["users.id"], name="fk_pb_approved_by", ondelete="SET NULL"),
            sa.ForeignKeyConstraint(["project_id"], ["projects.id"], name="fk_pb_project", ondelete="CASCADE"),
            sa.PrimaryKeyConstraint("id"),
            sa.UniqueConstraint("project_id", "version", name="uq_project_baseline_version"),
        )
    insp_pb = None if offline else sa.inspect(bind)
    _ensure_index(insp_pb, "project_baselines", "ix_project_baselines_project_id", ["project_id"])
    _ensure_index(insp_pb, "project_baselines", "ix_project_baselines_project_current", ["project_id", "is_current"])

    # 7. Activities
    if "activities" not in existing_tables:
        op.create_table(
            "activities",
            sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
            sa.Column("project_id", sa.Integer(), nullable=False),
            sa.Column("parent_activity_id", sa.Integer(), nullable=True),
            sa.Column("activity_code", sa.String(length=64), nullable=False),
            sa.Column("name", sa.String(length=255), nullable=False),
            sa.Column("description", sa.Text(), nullable=True),
            sa.Column("block_zone", sa.String(length=100), nullable=True),
            sa.Column("floor_label", sa.String(length=100), nullable=True),
            sa.Column("activity_type", sa.String(length=64), server_default="CONSTRUCTION", nullable=False),
            sa.Column("tracking_method", sa.String(length=32), server_default="QUANTITY", nullable=False),
            sa.Column("planned_total_quantity", sa.Numeric(precision=18, scale=4), nullable=False),
            sa.Column("unit_code", sa.String(length=32), nullable=False),
            sa.Column("budget_amount", sa.Numeric(precision=18, scale=2), nullable=True),
            sa.Column("currency_code", sa.String(length=3), nullable=True),
            sa.Column("baseline_start", sa.Date(), nullable=False),
            sa.Column("baseline_finish", sa.Date(), nullable=False),
            sa.Column("is_milestone", sa.Boolean(), server_default=sa.false(), nullable=False),
            sa.Column("is_active", sa.Boolean(), server_default=sa.true(), nullable=False),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
            sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
            sa.CheckConstraint("planned_total_quantity >= 0", name="ck_activity_quantity_nonneg"),
            sa.CheckConstraint("budget_amount IS NULL OR budget_amount >= 0", name="ck_activity_budget_nonneg"),
            sa.CheckConstraint("baseline_finish >= baseline_start", name="ck_activity_baseline_dates"),
            sa.ForeignKeyConstraint(["parent_activity_id"], ["activities.id"], name="fk_activities_parent", ondelete="SET NULL"),
            sa.ForeignKeyConstraint(["project_id"], ["projects.id"], name="fk_activities_project", ondelete="CASCADE"),
            sa.PrimaryKeyConstraint("id"),
            sa.UniqueConstraint("project_id", "activity_code", name="uq_project_activity_code"),
        )
    insp_act = None if offline else sa.inspect(bind)
    _ensure_index(insp_act, "activities", "ix_activities_project_id", ["project_id"])
    _ensure_index(insp_act, "activities", "ix_activities_parent_activity_id", ["parent_activity_id"])
    _ensure_index(insp_act, "activities", "ix_activities_project_zone_floor", ["project_id", "block_zone", "floor_label"])

    # 8. Activity Dependencies
    if "activity_dependencies" not in existing_tables:
        op.create_table(
            "activity_dependencies",
            sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
            sa.Column("project_id", sa.Integer(), nullable=False),
            sa.Column("predecessor_activity_id", sa.Integer(), nullable=False),
            sa.Column("successor_activity_id", sa.Integer(), nullable=False),
            sa.Column("dependency_type", sa.String(length=8), server_default="FS", nullable=False),
            sa.Column("lag_working_days", sa.Integer(), server_default="0", nullable=False),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
            sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
            sa.CheckConstraint("predecessor_activity_id != successor_activity_id", name="ck_activity_dep_no_self_loop"),
            sa.CheckConstraint("dependency_type IN ('FS')", name="ck_activity_dep_fs_only"),
            sa.ForeignKeyConstraint(["predecessor_activity_id"], ["activities.id"], name="fk_ad_pred", ondelete="CASCADE"),
            sa.ForeignKeyConstraint(["project_id"], ["projects.id"], name="fk_ad_project", ondelete="CASCADE"),
            sa.ForeignKeyConstraint(["successor_activity_id"], ["activities.id"], name="fk_ad_succ", ondelete="CASCADE"),
            sa.PrimaryKeyConstraint("id"),
            sa.UniqueConstraint("predecessor_activity_id", "successor_activity_id", "dependency_type", name="uq_activity_dep"),
        )
    insp_ad = None if offline else sa.inspect(bind)
    _ensure_index(insp_ad, "activity_dependencies", "ix_activity_dependencies_project_id", ["project_id"])
    _ensure_index(insp_ad, "activity_dependencies", "ix_activity_dependencies_predecessor_activity_id", ["predecessor_activity_id"])
    _ensure_index(insp_ad, "activity_dependencies", "ix_activity_dependencies_successor_activity_id", ["successor_activity_id"])

    # 9. Activity Baseline Versions
    if "activity_baseline_versions" not in existing_tables:
        op.create_table(
            "activity_baseline_versions",
            sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
            sa.Column("activity_id", sa.Integer(), nullable=False),
            sa.Column("project_baseline_id", sa.Integer(), nullable=False),
            sa.Column("planned_total_quantity", sa.Numeric(precision=18, scale=4), nullable=False),
            sa.Column("unit_code", sa.String(length=32), nullable=False),
            sa.Column("baseline_start", sa.Date(), nullable=False),
            sa.Column("baseline_finish", sa.Date(), nullable=False),
            sa.Column("budget_amount", sa.Numeric(precision=18, scale=2), nullable=True),
            sa.Column("weight", sa.Numeric(precision=8, scale=4), server_default="1.0000", nullable=False),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
            sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
            sa.CheckConstraint("planned_total_quantity >= 0", name="ck_abv_quantity_nonneg"),
            sa.CheckConstraint("budget_amount IS NULL OR budget_amount >= 0", name="ck_abv_budget_nonneg"),
            sa.CheckConstraint("baseline_finish >= baseline_start", name="ck_abv_dates"),
            sa.CheckConstraint("weight >= 0", name="ck_abv_weight_nonneg"),
            sa.ForeignKeyConstraint(["activity_id"], ["activities.id"], name="fk_abv_activity", ondelete="CASCADE"),
            sa.ForeignKeyConstraint(["project_baseline_id"], ["project_baselines.id"], name="fk_abv_baseline", ondelete="CASCADE"),
            sa.PrimaryKeyConstraint("id"),
            sa.UniqueConstraint("activity_id", "project_baseline_id", name="uq_activity_project_baseline"),
        )
    insp_abv = None if offline else sa.inspect(bind)
    _ensure_index(insp_abv, "activity_baseline_versions", "ix_activity_baseline_versions_activity_id", ["activity_id"])
    _ensure_index(insp_abv, "activity_baseline_versions", "ix_activity_baseline_versions_project_baseline_id", ["project_baseline_id"])

    # 10. Audit Events
    if "audit_events" not in existing_tables:
        op.create_table(
            "audit_events",
            sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
            sa.Column("actor_id", sa.Integer(), nullable=True),
            sa.Column("entity_type", sa.String(length=64), nullable=False),
            sa.Column("entity_id", sa.String(length=64), nullable=False),
            sa.Column("action", sa.String(length=64), nullable=False),
            sa.Column("before_json", sa.Text(), nullable=True),
            sa.Column("after_json", sa.Text(), nullable=True),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
            sa.ForeignKeyConstraint(["actor_id"], ["users.id"], name="fk_audit_actor", ondelete="SET NULL"),
            sa.PrimaryKeyConstraint("id"),
        )
    insp_ae = None if offline else sa.inspect(bind)
    _ensure_index(insp_ae, "audit_events", "ix_audit_events_actor_id", ["actor_id"])
    _ensure_index(insp_ae, "audit_events", "ix_audit_events_created_at", ["created_at"])
    _ensure_index(insp_ae, "audit_events", "ix_audit_events_entity", ["entity_type", "entity_id"])


def downgrade() -> None:
    op.drop_index("ix_audit_events_entity", table_name="audit_events")
    op.drop_index("ix_audit_events_created_at", table_name="audit_events")
    op.drop_index("ix_audit_events_actor_id", table_name="audit_events")
    op.drop_table("audit_events")

    op.drop_index("ix_activity_baseline_versions_project_baseline_id", table_name="activity_baseline_versions")
    op.drop_index("ix_activity_baseline_versions_activity_id", table_name="activity_baseline_versions")
    op.drop_table("activity_baseline_versions")

    op.drop_index("ix_activity_dependencies_successor_activity_id", table_name="activity_dependencies")
    op.drop_index("ix_activity_dependencies_predecessor_activity_id", table_name="activity_dependencies")
    op.drop_index("ix_activity_dependencies_project_id", table_name="activity_dependencies")
    op.drop_table("activity_dependencies")

    op.drop_index("ix_activities_project_zone_floor", table_name="activities")
    op.drop_index("ix_activities_parent_activity_id", table_name="activities")
    op.drop_index("ix_activities_project_id", table_name="activities")
    op.drop_table("activities")

    op.drop_index("ix_project_baselines_project_current", table_name="project_baselines")
    op.drop_index("ix_project_baselines_project_id", table_name="project_baselines")
    op.drop_table("project_baselines")

    op.drop_index("ix_project_assignments_project_active", table_name="project_assignments")
    op.drop_index("ix_project_assignments_user_id", table_name="project_assignments")
    op.drop_index("ix_project_assignments_project_id", table_name="project_assignments")
    op.drop_table("project_assignments")

    with op.batch_alter_table("projects", schema=None) as batch_op:
        batch_op.drop_index("ix_projects_project_code")
        batch_op.drop_index("ix_projects_created_by")
        batch_op.drop_index("ix_projects_working_calendar_id")
        batch_op.drop_index("ix_projects_organization_id")
        batch_op.drop_constraint("ck_projects_approved_budget_nonneg", type_="check")
        batch_op.drop_constraint("fk_projects_created_by", type_="foreignkey")
        batch_op.drop_constraint("fk_projects_working_calendar_id", type_="foreignkey")
        batch_op.drop_constraint("fk_projects_organization_id", type_="foreignkey")
        batch_op.drop_column("lifecycle_status")
        batch_op.drop_column("approved_budget_amount")
        batch_op.drop_column("currency_code")
        batch_op.drop_column("timezone")
        batch_op.drop_column("project_type")
        batch_op.drop_column("project_code")
        batch_op.drop_column("created_by")
        batch_op.drop_column("working_calendar_id")
        batch_op.drop_column("organization_id")

    op.drop_index("ix_working_calendars_organization_id", table_name="working_calendars")
    op.drop_table("working_calendars")

    op.drop_index("ix_users_email", table_name="users")
    op.drop_index("ix_users_organization_id", table_name="users")
    op.drop_table("users")

    op.drop_index("ix_organizations_slug", table_name="organizations")
    op.drop_table("organizations")
