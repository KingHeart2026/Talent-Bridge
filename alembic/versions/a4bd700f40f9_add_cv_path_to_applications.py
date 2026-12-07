"""add cv path to applications

Revision ID: a4bd700f40f9
Revises: b5878a91b6af
Create Date: 2026-12-01 02:05:51.833410

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = 'a4bd700f40f9'
down_revision: Union[str, Sequence[str], None] = 'b5878a91b6af'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    pass

def downgrade() -> None:
    """Downgrade schema."""
    pass
