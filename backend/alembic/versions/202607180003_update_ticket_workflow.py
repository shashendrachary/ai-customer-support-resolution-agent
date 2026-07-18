"""update ticket workflow

Revision ID: 202607180003
Revises: 202607180002
Create Date: 2026-07-18
"""

from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op

revision: str = "202607180003"
down_revision: str | None = "202607180002"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    """Add ticket assignment and workflow columns."""
    bind = op.get_bind()

    op.add_column("support_tickets", sa.Column("assigned_agent_id", sa.Uuid(), nullable=True))
    op.add_column("support_tickets", sa.Column("resolved_at", sa.DateTime(), nullable=True))
    op.add_column("support_tickets", sa.Column("closed_at", sa.DateTime(), nullable=True))
    op.create_index(
        op.f("ix_support_tickets_assigned_agent_id"),
        "support_tickets",
        ["assigned_agent_id"],
        unique=False,
    )
    op.create_foreign_key(
        op.f("fk_support_tickets_assigned_agent_id_support_agents"),
        "support_tickets",
        "support_agents",
        ["assigned_agent_id"],
        ["id"],
    )

    if bind.dialect.name == "postgresql":
        _replace_postgresql_ticket_priority()
        _replace_postgresql_ticket_status()
    else:
        op.execute(
            """
            UPDATE support_tickets
            SET priority = 'CRITICAL'
            WHERE priority = 'URGENT'
            """
        )
        op.execute(
            """
            UPDATE support_tickets
            SET status = 'WAITING_CUSTOMER'
            WHERE status = 'WAITING_ON_CUSTOMER'
            """
        )


def downgrade() -> None:
    """Remove ticket assignment and workflow columns."""
    bind = op.get_bind()

    op.drop_constraint(
        op.f("fk_support_tickets_assigned_agent_id_support_agents"),
        "support_tickets",
        type_="foreignkey",
    )
    op.drop_index(op.f("ix_support_tickets_assigned_agent_id"), table_name="support_tickets")
    op.drop_column("support_tickets", "closed_at")
    op.drop_column("support_tickets", "resolved_at")
    op.drop_column("support_tickets", "assigned_agent_id")

    if bind.dialect.name == "postgresql":
        _restore_postgresql_ticket_priority()
        _restore_postgresql_ticket_status()
    else:
        op.execute(
            """
            UPDATE support_tickets
            SET priority = 'URGENT'
            WHERE priority = 'CRITICAL'
            """
        )
        op.execute(
            """
            UPDATE support_tickets
            SET status = 'WAITING_ON_CUSTOMER'
            WHERE status = 'WAITING_CUSTOMER'
            """
        )
        op.execute(
            """
            UPDATE support_tickets
            SET status = 'IN_PROGRESS'
            WHERE status = 'ASSIGNED'
            """
        )


def _replace_postgresql_ticket_priority() -> None:
    """Replace PostgreSQL ticket priority enum safely."""
    op.execute("DROP TYPE IF EXISTS ticket_priority_new")
    op.execute("CREATE TYPE ticket_priority_new AS ENUM ('LOW', 'MEDIUM', 'HIGH', 'CRITICAL')")
    op.execute(
        """
        ALTER TABLE support_tickets
        ALTER COLUMN priority TYPE ticket_priority_new
        USING (
            CASE
                WHEN priority::text = 'URGENT' THEN 'CRITICAL'
                ELSE priority::text
            END
        )::ticket_priority_new
        """
    )
    op.execute("DROP TYPE ticket_priority")
    op.execute("ALTER TYPE ticket_priority_new RENAME TO ticket_priority")


def _replace_postgresql_ticket_status() -> None:
    """Replace PostgreSQL ticket status enum safely."""
    op.execute("DROP TYPE IF EXISTS ticket_status_new")
    op.execute(
        """
        CREATE TYPE ticket_status_new AS ENUM (
            'OPEN',
            'ASSIGNED',
            'IN_PROGRESS',
            'WAITING_CUSTOMER',
            'RESOLVED',
            'CLOSED'
        )
        """
    )
    op.execute(
        """
        ALTER TABLE support_tickets
        ALTER COLUMN status TYPE ticket_status_new
        USING (
            CASE
                WHEN status::text = 'WAITING_ON_CUSTOMER' THEN 'WAITING_CUSTOMER'
                ELSE status::text
            END
        )::ticket_status_new
        """
    )
    op.execute("DROP TYPE ticket_status")
    op.execute("ALTER TYPE ticket_status_new RENAME TO ticket_status")


def _restore_postgresql_ticket_priority() -> None:
    """Restore previous PostgreSQL ticket priority enum."""
    op.execute("DROP TYPE IF EXISTS ticket_priority_old")
    op.execute("CREATE TYPE ticket_priority_old AS ENUM ('LOW', 'MEDIUM', 'HIGH', 'URGENT')")
    op.execute(
        """
        ALTER TABLE support_tickets
        ALTER COLUMN priority TYPE ticket_priority_old
        USING (
            CASE
                WHEN priority::text = 'CRITICAL' THEN 'URGENT'
                ELSE priority::text
            END
        )::ticket_priority_old
        """
    )
    op.execute("DROP TYPE ticket_priority")
    op.execute("ALTER TYPE ticket_priority_old RENAME TO ticket_priority")


def _restore_postgresql_ticket_status() -> None:
    """Restore previous PostgreSQL ticket status enum."""
    op.execute("DROP TYPE IF EXISTS ticket_status_old")
    op.execute(
        """
        CREATE TYPE ticket_status_old AS ENUM (
            'OPEN',
            'IN_PROGRESS',
            'WAITING_ON_CUSTOMER',
            'RESOLVED',
            'CLOSED'
        )
        """
    )
    op.execute(
        """
        ALTER TABLE support_tickets
        ALTER COLUMN status TYPE ticket_status_old
        USING (
            CASE
                WHEN status::text = 'ASSIGNED' THEN 'IN_PROGRESS'
                WHEN status::text = 'WAITING_CUSTOMER' THEN 'WAITING_ON_CUSTOMER'
                ELSE status::text
            END
        )::ticket_status_old
        """
    )
    op.execute("DROP TYPE ticket_status")
    op.execute("ALTER TYPE ticket_status_old RENAME TO ticket_status")
