"""enable vector extension

Revision ID: 045338c61f2e
Revises: a70e1b31097b
Create Date: 2026-12-07 11:23:16.948243

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '045338c61f2e'
down_revision: Union[str, Sequence[str], None] = 'a70e1b31097b'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.execute("CREATE EXTENSION IF NOT EXISTS vector")


def downgrade() -> None:
    """Downgrade schema."""
    pass
