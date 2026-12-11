"""Milestone 1.2: Add password_hash column to users for Argon2id identity & auth.

Revision ID: 0003_identity_auth
Revises: 0002_m1_1_foundation
Create Date: 2026-12-11 10:20:00
"""
from typing import Sequence, Union
from alembic import op
import sqlalchemy as sa

revision: str = "0003_identity_auth"
down_revision: Union[str, Sequence[str], None] = "0002_m1_1_foundation"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    from alembic import context as alembic_context

    offline = alembic_context.is_offline_mode()
    if offline:
        existing_cols = set()
    else:
        insp = sa.inspect(op.get_bind())
        existing_cols = {c["name"] for c in insp.get_columns("users")}

    if "password_hash" not in existing_cols:
        with op.batch_alter_table("users", schema=None) as batch_op:
            batch_op.add_column(
                sa.Column("password_hash", sa.String(length=255), server_default="", nullable=False)
            )


def downgrade() -> None:
    from alembic import context as alembic_context

    offline = alembic_context.is_offline_mode()
    if offline:
        existing_cols = {"password_hash"}
    else:
        insp = sa.inspect(op.get_bind())
        existing_cols = {c["name"] for c in insp.get_columns("users")}

    if "password_hash" in existing_cols:
        with op.batch_alter_table("users", schema=None) as batch_op:
            batch_op.drop_column("password_hash")
