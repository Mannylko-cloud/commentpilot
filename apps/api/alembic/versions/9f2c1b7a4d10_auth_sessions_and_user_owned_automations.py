"""auth: sessions, roles and user-owned automations

Revision ID: 9f2c1b7a4d10
Revises: e6ad0aecc0c4
Create Date: 2026-12-07 23:30:00.000000
"""

from __future__ import annotations

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "9f2c1b7a4d10"
down_revision: Union[str, None] = "e6ad0aecc0c4"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # --- users: profile, role, status ---------------------------------------
    with op.batch_alter_table("users", schema=None) as batch_op:
        batch_op.add_column(sa.Column("name", sa.String(length=80), nullable=True))
        batch_op.add_column(
            sa.Column(
                "role", sa.String(length=16), nullable=False, server_default="user"
            )
        )
        batch_op.add_column(
            sa.Column(
                "is_active", sa.Boolean(), nullable=False, server_default=sa.true()
            )
        )
        batch_op.add_column(
            sa.Column("last_login_at", sa.DateTime(timezone=True), nullable=True)
        )

    # --- server-side sessions ----------------------------------------------
    op.create_table(
        "user_sessions",
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("user_id", sa.String(length=36), nullable=False),
        sa.Column("token_hash", sa.String(length=64), nullable=False),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("last_seen_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("ip", sa.String(length=64), nullable=True),
        sa.Column("user_agent", sa.String(length=255), nullable=True),
        sa.Column("revoked_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("(CURRENT_TIMESTAMP)"),
            nullable=False,
        ),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    with op.batch_alter_table("user_sessions", schema=None) as batch_op:
        batch_op.create_index(
            batch_op.f("ix_user_sessions_user_id"), ["user_id"], unique=False
        )
        batch_op.create_index(
            batch_op.f("ix_user_sessions_token_hash"), ["token_hash"], unique=True
        )

    # --- automations become user owned -------------------------------------
    # Pre-auth automation rows were single-tenant dev data with no owner. They
    # cannot be attributed to a user, so they are removed rather than silently
    # handed to whoever signs up first.
    op.execute("DELETE FROM automations")

    with op.batch_alter_table("automations", schema=None) as batch_op:
        batch_op.drop_constraint("uq_automation_type", type_="unique")
        batch_op.add_column(sa.Column("user_id", sa.String(length=36), nullable=False))
        batch_op.create_foreign_key(
            "fk_automations_user_id_users",
            "users",
            ["user_id"],
            ["id"],
            ondelete="CASCADE",
        )
        batch_op.create_index(
            batch_op.f("ix_automations_user_id"), ["user_id"], unique=False
        )

    # One workspace-default row per (user, type) and one account row per
    # (account, type). Partial indexes are needed because NULL account ids do
    # not collide in a normal UNIQUE constraint.
    op.create_index(
        "uq_automation_user_default_type",
        "automations",
        ["user_id", "type"],
        unique=True,
        sqlite_where=sa.text("ig_account_id IS NULL"),
        postgresql_where=sa.text("ig_account_id IS NULL"),
    )
    op.create_index(
        "uq_automation_account_type",
        "automations",
        ["ig_account_id", "type"],
        unique=True,
        sqlite_where=sa.text("ig_account_id IS NOT NULL"),
        postgresql_where=sa.text("ig_account_id IS NOT NULL"),
    )


def downgrade() -> None:
    op.drop_index(
        "uq_automation_account_type",
        table_name="automations",
        sqlite_where=sa.text("ig_account_id IS NOT NULL"),
        postgresql_where=sa.text("ig_account_id IS NOT NULL"),
    )
    op.drop_index(
        "uq_automation_user_default_type",
        table_name="automations",
        sqlite_where=sa.text("ig_account_id IS NULL"),
        postgresql_where=sa.text("ig_account_id IS NULL"),
    )

    with op.batch_alter_table("automations", schema=None) as batch_op:
        batch_op.drop_index(batch_op.f("ix_automations_user_id"))
        batch_op.drop_constraint(
            "fk_automations_user_id_users", type_="foreignkey"
        )
        batch_op.drop_column("user_id")
        batch_op.create_unique_constraint(
            "uq_automation_type", ["ig_account_id", "type"]
        )

    with op.batch_alter_table("user_sessions", schema=None) as batch_op:
        batch_op.drop_index(batch_op.f("ix_user_sessions_token_hash"))
        batch_op.drop_index(batch_op.f("ix_user_sessions_user_id"))
    op.drop_table("user_sessions")

    with op.batch_alter_table("users", schema=None) as batch_op:
        batch_op.drop_column("last_login_at")
        batch_op.drop_column("is_active")
        batch_op.drop_column("role")
        batch_op.drop_column("name")
