"""create notifications

Revision ID: 202607180005
Revises: 202607180004
Create Date: 2026-07-18
"""

from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op

revision: str = "202607180005"
down_revision: str | None = "202607180004"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    """Create notification management table."""
    notification_type = sa.Enum("EMAIL", "IN_APP", "SYSTEM", name="notification_type")
    notification_status = sa.Enum("UNREAD", "READ", name="notification_status")
    recipient_type = sa.Enum("CUSTOMER", "AGENT", "ADMIN", name="recipient_type")

    op.create_table(
        "notifications",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.Column("title", sa.String(length=255), nullable=False),
        sa.Column("message", sa.Text(), nullable=False),
        sa.Column("notification_type", notification_type, nullable=False),
        sa.Column("status", notification_status, nullable=False),
        sa.Column("recipient_type", recipient_type, nullable=False),
        sa.Column("recipient_id", sa.Uuid(), nullable=False),
        sa.Column("related_ticket_id", sa.Uuid(), nullable=True),
        sa.Column("related_conversation_id", sa.Uuid(), nullable=True),
        sa.Column("read_at", sa.DateTime(), nullable=True),
        sa.ForeignKeyConstraint(["related_conversation_id"], ["conversations.id"]),
        sa.ForeignKeyConstraint(["related_ticket_id"], ["support_tickets.id"]),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(op.f("ix_notifications_id"), "notifications", ["id"], unique=False)
    op.create_index(op.f("ix_notifications_title"), "notifications", ["title"], unique=False)
    op.create_index(
        op.f("ix_notifications_notification_type"),
        "notifications",
        ["notification_type"],
        unique=False,
    )
    op.create_index(op.f("ix_notifications_status"), "notifications", ["status"], unique=False)
    op.create_index(
        op.f("ix_notifications_recipient_type"),
        "notifications",
        ["recipient_type"],
        unique=False,
    )
    op.create_index(
        op.f("ix_notifications_recipient_id"),
        "notifications",
        ["recipient_id"],
        unique=False,
    )
    op.create_index(
        op.f("ix_notifications_related_ticket_id"),
        "notifications",
        ["related_ticket_id"],
        unique=False,
    )
    op.create_index(
        op.f("ix_notifications_related_conversation_id"),
        "notifications",
        ["related_conversation_id"],
        unique=False,
    )


def downgrade() -> None:
    """Drop notification management table."""
    op.drop_index(op.f("ix_notifications_related_conversation_id"), table_name="notifications")
    op.drop_index(op.f("ix_notifications_related_ticket_id"), table_name="notifications")
    op.drop_index(op.f("ix_notifications_recipient_id"), table_name="notifications")
    op.drop_index(op.f("ix_notifications_recipient_type"), table_name="notifications")
    op.drop_index(op.f("ix_notifications_status"), table_name="notifications")
    op.drop_index(op.f("ix_notifications_notification_type"), table_name="notifications")
    op.drop_index(op.f("ix_notifications_title"), table_name="notifications")
    op.drop_index(op.f("ix_notifications_id"), table_name="notifications")
    op.drop_table("notifications")

    bind = op.get_bind()
    if bind.dialect.name == "postgresql":
        op.execute("DROP TYPE IF EXISTS recipient_type")
        op.execute("DROP TYPE IF EXISTS notification_status")
        op.execute("DROP TYPE IF EXISTS notification_type")
