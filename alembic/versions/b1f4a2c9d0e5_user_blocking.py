"""user blocking fields

Revision ID: b1f4a2c9d0e5
Revises: 23567c11f1c4
Create Date: 2026-11-27 17:00:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = 'b1f4a2c9d0e5'
down_revision: Union[str, None] = '23567c11f1c4'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column('users', sa.Column('is_blocked', sa.Boolean(), nullable=False, server_default=sa.false()))
    op.add_column('users', sa.Column('blocked_reason', sa.String(), nullable=True))
    op.add_column('users', sa.Column('blocked_by', sa.Integer(), nullable=True))
    op.add_column('users', sa.Column('blocked_by_name', sa.String(), nullable=True))
    op.add_column('users', sa.Column('blocked_at', sa.DateTime(), nullable=True))


def downgrade() -> None:
    op.drop_column('users', 'blocked_at')
    op.drop_column('users', 'blocked_by_name')
    op.drop_column('users', 'blocked_by')
    op.drop_column('users', 'blocked_reason')
    op.drop_column('users', 'is_blocked')
