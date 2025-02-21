"""empty message

Revision ID: 786cff9d7f7f
Revises: 084882f22b80, 19865de5c8e2
Create Date: 2025-02-21 19:07:54.570667

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '786cff9d7f7f'
down_revision: Union[str, None] = ('084882f22b80', '19865de5c8e2')
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    pass


def downgrade() -> None:
    pass
