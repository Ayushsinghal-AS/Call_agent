"""add leads.sales_owner

Revision ID: 0002
Revises: 0001
Create Date: 2026-08-03

Nullable column, not populated by any upstream source yet -- exists so the
dashboard's "sales owner" filter is ready the moment that data starts
flowing in from the sales team's process.
"""
from typing import Sequence, Union

import sqlalchemy as sa

from alembic import op

revision: str = "0002"
down_revision: Union[str, None] = "0001"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column("leads", sa.Column("sales_owner", sa.String(255), nullable=True))


def downgrade() -> None:
    op.drop_column("leads", "sales_owner")
