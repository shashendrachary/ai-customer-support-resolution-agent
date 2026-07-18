"""create support agents

Revision ID: 202607180002
Revises: 202607180001
Create Date: 2026-07-18
"""

from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op

revision: str = "202607180002"
down_revision: str | None = "202607180001"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    """Create support agent management tables."""
    agent_role = sa.Enum("ADMIN", "SUPERVISOR", "AGENT", name="agent_role")
    agent_status = sa.Enum("AVAILABLE", "BUSY", "OFFLINE", "ON_LEAVE", name="agent_status")

    op.create_table(
        "support_agents",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.Column("updated_at", sa.DateTime(), nullable=False),
        sa.Column("employee_id", sa.String(length=64), nullable=False),
        sa.Column("first_name", sa.String(length=100), nullable=False),
        sa.Column("last_name", sa.String(length=100), nullable=False),
        sa.Column("email", sa.String(length=320), nullable=False),
        sa.Column("phone", sa.String(length=32), nullable=True),
        sa.Column("department", sa.String(length=120), nullable=False),
        sa.Column("role", agent_role, nullable=False),
        sa.Column("status", agent_status, nullable=False),
        sa.Column("max_active_tickets", sa.Integer(), nullable=False),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(op.f("ix_support_agents_id"), "support_agents", ["id"], unique=False)
    op.create_index(
        op.f("ix_support_agents_employee_id"),
        "support_agents",
        ["employee_id"],
        unique=True,
    )
    op.create_index(op.f("ix_support_agents_first_name"), "support_agents", ["first_name"])
    op.create_index(op.f("ix_support_agents_last_name"), "support_agents", ["last_name"])
    op.create_index(op.f("ix_support_agents_email"), "support_agents", ["email"], unique=True)
    op.create_index(op.f("ix_support_agents_phone"), "support_agents", ["phone"], unique=True)
    op.create_index(op.f("ix_support_agents_department"), "support_agents", ["department"])
    op.create_index(op.f("ix_support_agents_role"), "support_agents", ["role"])
    op.create_index(op.f("ix_support_agents_status"), "support_agents", ["status"])


def downgrade() -> None:
    """Drop support agent management tables."""
    op.drop_index(op.f("ix_support_agents_status"), table_name="support_agents")
    op.drop_index(op.f("ix_support_agents_role"), table_name="support_agents")
    op.drop_index(op.f("ix_support_agents_department"), table_name="support_agents")
    op.drop_index(op.f("ix_support_agents_phone"), table_name="support_agents")
    op.drop_index(op.f("ix_support_agents_email"), table_name="support_agents")
    op.drop_index(op.f("ix_support_agents_last_name"), table_name="support_agents")
    op.drop_index(op.f("ix_support_agents_first_name"), table_name="support_agents")
    op.drop_index(op.f("ix_support_agents_employee_id"), table_name="support_agents")
    op.drop_index(op.f("ix_support_agents_id"), table_name="support_agents")
    op.drop_table("support_agents")

    bind = op.get_bind()
    if bind.dialect.name == "postgresql":
        sa.Enum("AVAILABLE", "BUSY", "OFFLINE", "ON_LEAVE", name="agent_status").drop(
            bind,
            checkfirst=True,
        )
        sa.Enum("ADMIN", "SUPERVISOR", "AGENT", name="agent_role").drop(
            bind,
            checkfirst=True,
        )
