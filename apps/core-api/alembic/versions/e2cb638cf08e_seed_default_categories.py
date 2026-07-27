"""seed default categories

Revision ID: e2cb638cf08e
Revises: f8233f25fa85
Create Date: 2026-07-24 19:27:32.142308

"""
import uuid
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = 'e2cb638cf08e'
down_revision: Union[str, None] = 'f8233f25fa85'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

DEFAULT_CATEGORIES = [
    "Income",
    "Housing",
    "Transportation",
    "Food & Dining",
    "Shopping",
    "Entertainment",
    "Health",
    "Bills & Utilities",
    "Savings & Investments",
    "Transfer",
    "Other",
]

categories_table = sa.table(
    "categories",
    sa.column("id", sa.Uuid()),
    sa.column("name", sa.String()),
    sa.column("parent_id", sa.Uuid()),
    sa.column("is_system", sa.Boolean()),
)


def upgrade() -> None:
    op.bulk_insert(
        categories_table,
        [
            {"id": uuid.uuid4(), "name": name, "parent_id": None, "is_system": True}
            for name in DEFAULT_CATEGORIES
        ],
    )


def downgrade() -> None:
    op.execute(
        categories_table.delete().where(categories_table.c.name.in_(DEFAULT_CATEGORIES))
    )
