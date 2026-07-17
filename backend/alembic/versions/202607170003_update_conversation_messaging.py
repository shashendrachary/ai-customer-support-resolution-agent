"""update conversation messaging

Revision ID: 202607170003
Revises: 202607170002
Create Date: 2026-07-17
"""

from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op

revision: str = "202607170003"
down_revision: str | None = "202607170002"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    """Add conversation status and richer message metadata."""

    bind = op.get_bind()

    # Existing enum update
    if bind.dialect.name == "postgresql":
        op.execute("ALTER TYPE sender_type ADD VALUE IF NOT EXISTS 'AI'")

    # ------------------------------------------------------------------
    # ENUM DEFINITIONS
    # ------------------------------------------------------------------
    conversation_status = sa.Enum(
        "OPEN",
        "CLOSED",
        "ARCHIVED",
        name="conversation_status",
    )

    message_type = sa.Enum(
        "TEXT",
        "IMAGE",
        "FILE",
        "SYSTEM",
        name="message_type",
    )

    # ------------------------------------------------------------------
    # CREATE ENUMS BEFORE USING THEM
    # ------------------------------------------------------------------
    if bind.dialect.name == "postgresql":
        conversation_status.create(bind, checkfirst=True)
        message_type.create(bind, checkfirst=True)

    # ------------------------------------------------------------------
    # CONVERSATIONS
    # ------------------------------------------------------------------
    op.add_column(
        "conversations",
        sa.Column(
            "status",
            conversation_status,
            nullable=False,
            server_default="OPEN",
        ),
    )

    op.create_index(
        op.f("ix_conversations_status"),
        "conversations",
        ["status"],
        unique=False,
    )

    op.alter_column(
        "conversations",
        "status",
        server_default=None,
    )

    # ------------------------------------------------------------------
    # MESSAGES
    # ------------------------------------------------------------------
    op.add_column(
        "messages",
        sa.Column(
            "message_type",
            message_type,
            nullable=False,
            server_default="TEXT",
        ),
    )

    op.add_column(
        "messages",
        sa.Column(
            "attachments",
            sa.JSON(),
            nullable=False,
            server_default="[]",
        ),
    )

    op.create_index(
        op.f("ix_messages_message_type"),
        "messages",
        ["message_type"],
        unique=False,
    )

    op.alter_column(
        "messages",
        "message_type",
        server_default=None,
    )

    op.alter_column(
        "messages",
        "attachments",
        server_default=None,
    )


def downgrade() -> None:
    """Remove conversation messaging metadata."""

    bind = op.get_bind()

    op.drop_index(
        op.f("ix_messages_message_type"),
        table_name="messages",
    )

    op.drop_column("messages", "attachments")
    op.drop_column("messages", "message_type")

    op.drop_index(
        op.f("ix_conversations_status"),
        table_name="conversations",
    )

    op.drop_column("conversations", "status")

    # ------------------------------------------------------------------
    # DROP ENUMS
    # ------------------------------------------------------------------
    if bind.dialect.name == "postgresql":
        message_type = sa.Enum(
            "TEXT",
            "IMAGE",
            "FILE",
            "SYSTEM",
            name="message_type",
        )

        conversation_status = sa.Enum(
            "OPEN",
            "CLOSED",
            "ARCHIVED",
            name="conversation_status",
        )

        message_type.drop(bind, checkfirst=True)
        conversation_status.drop(bind, checkfirst=True)