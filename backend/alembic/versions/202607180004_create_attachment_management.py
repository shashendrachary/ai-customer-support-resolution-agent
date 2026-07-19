"""create attachment management

Revision ID: 202607180004
Revises: 202607180003
Create Date: 2026-07-18
"""

from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op

revision: str = "202607180004"
down_revision: str | None = "202607180003"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    """Update attachments table for local attachment management."""
    bind = op.get_bind()

    op.add_column("attachments", sa.Column("original_name", sa.String(length=255), nullable=True))
    op.add_column("attachments", sa.Column("mime_type", sa.String(length=120), nullable=True))
    op.add_column("attachments", sa.Column("file_size", sa.Integer(), nullable=True))
    op.add_column("attachments", sa.Column("storage_path", sa.String(length=2048), nullable=True))
    op.add_column("attachments", sa.Column("uploaded_by", sa.String(length=120), nullable=True))
    op.add_column("attachments", sa.Column("conversation_id", sa.Uuid(), nullable=True))

    op.execute("UPDATE attachments SET original_name = file_name")
    op.execute("UPDATE attachments SET mime_type = content_type")
    op.execute("UPDATE attachments SET file_size = size_bytes")
    op.execute("UPDATE attachments SET storage_path = storage_url")

    if bind.dialect.name == "postgresql":
        op.execute(
            """
            UPDATE attachments AS attachment
            SET conversation_id = message.conversation_id
            FROM messages AS message
            WHERE attachment.message_id = message.id
            """
        )
    else:
        op.execute(
            """
            UPDATE attachments
            SET conversation_id = (
                SELECT messages.conversation_id
                FROM messages
                WHERE messages.id = attachments.message_id
            )
            WHERE message_id IS NOT NULL
            """
        )

    op.alter_column("attachments", "original_name", nullable=False)
    op.alter_column("attachments", "mime_type", nullable=False)
    op.alter_column("attachments", "file_size", nullable=False)
    op.alter_column("attachments", "storage_path", nullable=False)

    op.create_index(op.f("ix_attachments_file_name"), "attachments", ["file_name"], unique=False)
    op.create_index(
        op.f("ix_attachments_original_name"),
        "attachments",
        ["original_name"],
        unique=False,
    )
    op.create_index(op.f("ix_attachments_mime_type"), "attachments", ["mime_type"], unique=False)
    op.create_index(
        op.f("ix_attachments_uploaded_by"),
        "attachments",
        ["uploaded_by"],
        unique=False,
    )
    op.create_index(
        op.f("ix_attachments_conversation_id"),
        "attachments",
        ["conversation_id"],
        unique=False,
    )
    op.create_foreign_key(
        op.f("fk_attachments_conversation_id_conversations"),
        "attachments",
        "conversations",
        ["conversation_id"],
        ["id"],
    )

    op.drop_index(op.f("ix_attachments_message_id"), table_name="attachments")
    op.drop_column("attachments", "owner_type")
    op.drop_column("attachments", "message_id")
    op.drop_column("attachments", "content_type")
    op.drop_column("attachments", "storage_url")
    op.drop_column("attachments", "size_bytes")
    op.drop_column("attachments", "updated_at")

    if bind.dialect.name == "postgresql":
        op.execute("DROP TYPE IF EXISTS attachment_owner_type")


def downgrade() -> None:
    """Restore the previous generic attachment table shape."""
    bind = op.get_bind()

    if bind.dialect.name == "postgresql":
        op.execute(
            """
            CREATE TYPE attachment_owner_type AS ENUM (
                'TICKET',
                'MESSAGE',
                'KNOWLEDGE_ARTICLE'
            )
            """
        )
        owner_type = sa.Enum(
            "TICKET",
            "MESSAGE",
            "KNOWLEDGE_ARTICLE",
            name="attachment_owner_type",
            create_type=False,
        )
    else:
        owner_type = sa.Enum(
            "TICKET",
            "MESSAGE",
            "KNOWLEDGE_ARTICLE",
            name="attachment_owner_type",
        )

    op.add_column(
        "attachments",
        sa.Column("updated_at", sa.DateTime(), nullable=True),
    )
    op.add_column("attachments", sa.Column("size_bytes", sa.Integer(), nullable=True))
    op.add_column("attachments", sa.Column("storage_url", sa.String(length=2048), nullable=True))
    op.add_column("attachments", sa.Column("content_type", sa.String(length=120), nullable=True))
    op.add_column("attachments", sa.Column("message_id", sa.Uuid(), nullable=True))
    op.add_column("attachments", sa.Column("owner_type", owner_type, nullable=True))

    op.execute("UPDATE attachments SET updated_at = created_at")
    op.execute("UPDATE attachments SET size_bytes = file_size")
    op.execute("UPDATE attachments SET storage_url = storage_path")
    op.execute("UPDATE attachments SET content_type = mime_type")
    op.execute(
        """
        UPDATE attachments
        SET owner_type = CASE
            WHEN ticket_id IS NOT NULL THEN 'TICKET'
            WHEN knowledge_article_id IS NOT NULL THEN 'KNOWLEDGE_ARTICLE'
            ELSE 'MESSAGE'
        END
        """
    )

    op.alter_column("attachments", "updated_at", nullable=False)
    op.alter_column("attachments", "size_bytes", nullable=False)
    op.alter_column("attachments", "storage_url", nullable=False)
    op.alter_column("attachments", "content_type", nullable=False)
    op.alter_column("attachments", "owner_type", nullable=False)

    op.create_foreign_key(
        op.f("fk_attachments_message_id_messages"),
        "attachments",
        "messages",
        ["message_id"],
        ["id"],
    )
    op.create_index(op.f("ix_attachments_message_id"), "attachments", ["message_id"], unique=False)

    op.drop_constraint(
        op.f("fk_attachments_conversation_id_conversations"),
        "attachments",
        type_="foreignkey",
    )
    op.drop_index(op.f("ix_attachments_conversation_id"), table_name="attachments")
    op.drop_index(op.f("ix_attachments_uploaded_by"), table_name="attachments")
    op.drop_index(op.f("ix_attachments_mime_type"), table_name="attachments")
    op.drop_index(op.f("ix_attachments_original_name"), table_name="attachments")
    op.drop_index(op.f("ix_attachments_file_name"), table_name="attachments")

    op.drop_column("attachments", "conversation_id")
    op.drop_column("attachments", "uploaded_by")
    op.drop_column("attachments", "storage_path")
    op.drop_column("attachments", "file_size")
    op.drop_column("attachments", "mime_type")
    op.drop_column("attachments", "original_name")
