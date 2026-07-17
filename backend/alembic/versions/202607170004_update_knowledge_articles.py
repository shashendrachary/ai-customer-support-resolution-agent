"""update knowledge articles

Revision ID: 202607170004
Revises: 202607170003
Create Date: 2026-07-17
"""

from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op

revision: str = "202607170004"
down_revision: str | None = "202607170003"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    """Add knowledge-base article metadata columns."""
    op.add_column(
        "knowledge_articles",
        sa.Column("summary", sa.Text(), nullable=False, server_default=""),
    )
    op.add_column(
        "knowledge_articles",
        sa.Column("category", sa.String(length=120), nullable=False, server_default="general"),
    )
    op.add_column("knowledge_articles", sa.Column("author_id", sa.Uuid(), nullable=True))

    op.alter_column("knowledge_articles", "summary", server_default=None)
    op.alter_column("knowledge_articles", "category", server_default=None)

    op.drop_index(op.f("ix_knowledge_articles_title"), table_name="knowledge_articles")
    op.create_index(
        op.f("ix_knowledge_articles_title"),
        "knowledge_articles",
        ["title"],
        unique=True,
    )
    op.create_index(
        op.f("ix_knowledge_articles_category"),
        "knowledge_articles",
        ["category"],
        unique=False,
    )
    op.create_index(
        op.f("ix_knowledge_articles_author_id"),
        "knowledge_articles",
        ["author_id"],
        unique=False,
    )
    op.create_foreign_key(
        op.f("fk_knowledge_articles_author_id_users"),
        "knowledge_articles",
        "users",
        ["author_id"],
        ["id"],
    )


def downgrade() -> None:
    """Remove knowledge-base article metadata columns."""
    op.drop_constraint(
        op.f("fk_knowledge_articles_author_id_users"),
        "knowledge_articles",
        type_="foreignkey",
    )
    op.drop_index(op.f("ix_knowledge_articles_author_id"), table_name="knowledge_articles")
    op.drop_index(op.f("ix_knowledge_articles_category"), table_name="knowledge_articles")
    op.drop_index(op.f("ix_knowledge_articles_title"), table_name="knowledge_articles")
    op.create_index(
        op.f("ix_knowledge_articles_title"),
        "knowledge_articles",
        ["title"],
        unique=False,
    )
    op.drop_column("knowledge_articles", "author_id")
    op.drop_column("knowledge_articles", "category")
    op.drop_column("knowledge_articles", "summary")
