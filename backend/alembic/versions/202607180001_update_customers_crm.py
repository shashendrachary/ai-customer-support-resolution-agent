"""update customers crm

Revision ID: 202607180001
Revises: 202607170004
Create Date: 2026-07-18
"""

from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op

revision: str = "202607180001"
down_revision: str | None = "202607170004"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    """Update customers table for CRM management."""
    bind = op.get_bind()

    op.add_column("customers", sa.Column("customer_number", sa.String(length=32), nullable=True))
    op.add_column("customers", sa.Column("first_name", sa.String(length=100), nullable=True))
    op.add_column("customers", sa.Column("last_name", sa.String(length=100), nullable=True))
    op.add_column("customers", sa.Column("phone", sa.String(length=32), nullable=True))
    op.add_column("customers", sa.Column("company", sa.String(length=200), nullable=True))

    if bind.dialect.name == "postgresql":
        op.execute(
            """
            WITH numbered AS (
                SELECT id, ROW_NUMBER() OVER (ORDER BY created_at, id) AS row_number
                FROM customers
            )
            UPDATE customers AS c
            SET customer_number = 'CUS-2026-' || LPAD(numbered.row_number::text, 6, '0')
            FROM numbered
            WHERE c.id = numbered.id
            """
        )
        op.execute(
            """
            UPDATE customers
            SET
                first_name = COALESCE(
                    NULLIF(SPLIT_PART(full_name, ' ', 1), ''),
                    'Unknown'
                ),
                last_name = COALESCE(
                    NULLIF(
                        TRIM(
                            SUBSTRING(
                                full_name FROM LENGTH(SPLIT_PART(full_name, ' ', 1)) + 1
                            )
                        ),
                        ''
                    ),
                    'Unknown'
                ),
                phone = phone_number,
                company = company_name
            """
        )
        op.execute("DROP TYPE IF EXISTS customer_status_new")
        op.execute("CREATE TYPE customer_status_new AS ENUM ('ACTIVE', 'INACTIVE', 'BLOCKED')")
        op.execute(
            """
            ALTER TABLE customers
            ALTER COLUMN status TYPE customer_status_new
            USING (
                CASE
                    WHEN status::text = 'SUSPENDED' THEN 'BLOCKED'
                    ELSE status::text
                END
            )::customer_status_new
            """
        )
        op.execute("DROP TYPE customer_status")
        op.execute("ALTER TYPE customer_status_new RENAME TO customer_status")
    else:
        op.execute(
            """
            UPDATE customers
            SET
                customer_number = 'CUS-2026-' || printf('%06d', rowid),
                first_name = COALESCE(
                    NULLIF(substr(full_name, 1, instr(full_name || ' ', ' ') - 1), ''),
                    'Unknown'
                ),
                last_name = COALESCE(
                    NULLIF(trim(substr(full_name, instr(full_name || ' ', ' ') + 1)), ''),
                    'Unknown'
                ),
                phone = phone_number,
                company = company_name
            """
        )

    op.alter_column("customers", "customer_number", nullable=False)
    op.alter_column("customers", "first_name", nullable=False)
    op.alter_column("customers", "last_name", nullable=False)

    op.drop_index(op.f("ix_customers_full_name"), table_name="customers")
    op.drop_column("customers", "company_name")
    op.drop_column("customers", "phone_number")
    op.drop_column("customers", "full_name")

    op.create_index(
        op.f("ix_customers_customer_number"),
        "customers",
        ["customer_number"],
        unique=True,
    )
    op.create_index(op.f("ix_customers_first_name"), "customers", ["first_name"], unique=False)
    op.create_index(op.f("ix_customers_last_name"), "customers", ["last_name"], unique=False)
    op.create_index(op.f("ix_customers_phone"), "customers", ["phone"], unique=True)


def downgrade() -> None:
    """Restore the previous customer table shape."""
    bind = op.get_bind()

    op.add_column("customers", sa.Column("full_name", sa.String(length=200), nullable=True))
    op.add_column("customers", sa.Column("phone_number", sa.String(length=32), nullable=True))
    op.add_column("customers", sa.Column("company_name", sa.String(length=200), nullable=True))

    op.execute(
        """
        UPDATE customers
        SET
            full_name = trim(first_name || ' ' || last_name),
            phone_number = phone,
            company_name = company
        """
    )

    op.alter_column("customers", "full_name", nullable=False)

    op.drop_index(op.f("ix_customers_phone"), table_name="customers")
    op.drop_index(op.f("ix_customers_last_name"), table_name="customers")
    op.drop_index(op.f("ix_customers_first_name"), table_name="customers")
    op.drop_index(op.f("ix_customers_customer_number"), table_name="customers")
    op.drop_column("customers", "company")
    op.drop_column("customers", "phone")
    op.drop_column("customers", "last_name")
    op.drop_column("customers", "first_name")
    op.drop_column("customers", "customer_number")

    op.create_index(op.f("ix_customers_full_name"), "customers", ["full_name"], unique=False)

    if bind.dialect.name == "postgresql":
        op.execute("DROP TYPE IF EXISTS customer_status_old")
        op.execute("CREATE TYPE customer_status_old AS ENUM ('ACTIVE', 'INACTIVE', 'SUSPENDED')")
        op.execute(
            """
            ALTER TABLE customers
            ALTER COLUMN status TYPE customer_status_old
            USING (
                CASE
                    WHEN status::text = 'BLOCKED' THEN 'SUSPENDED'
                    ELSE status::text
                END
            )::customer_status_old
            """
        )
        op.execute("DROP TYPE customer_status")
        op.execute("ALTER TYPE customer_status_old RENAME TO customer_status")
