"""empty message

Revision ID: 65d6940d23a0
Revises: 4447376a0880, 96e061b0431e
Create Date: 2025-02-28 14:18:19.649695

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '65d6940d23a0'
down_revision: Union[str, None] = ('4447376a0880', '96e061b0431e')
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    pass


def downgrade() -> None:
    pass
