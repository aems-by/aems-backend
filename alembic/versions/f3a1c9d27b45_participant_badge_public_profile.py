"""participant.badge — бейдж-иконка; public_profile — публичные профили

Revision ID: f3a1c9d27b45
Revises: d4a7c1e9b3f2
Create Date: 2026-12-01 10:00:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = 'f3a1c9d27b45'
down_revision: Union[str, None] = 'd4a7c1e9b3f2'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # служебный бейдж участника: bug | team | code | heart; "" — без бейджа
    op.add_column(
        'participant',
        sa.Column('badge', sa.String(), nullable=False, server_default=''),
    )

    # публичный профиль участника: aems.by/{slug}
    op.create_table(
        'public_profile',
        sa.Column('id', sa.Integer(), autoincrement=True, nullable=False),
        sa.Column('slug', sa.String(), nullable=False),
        sa.Column('participant_id', sa.Integer(), nullable=False),
        sa.Column('title', sa.String(), nullable=True),
        sa.Column('bio', sa.Text(), nullable=True),
        sa.Column('metrics', sa.JSON(), nullable=False, server_default='[]'),
        sa.Column(
            'is_published', sa.Boolean(), nullable=False, server_default='true'
        ),
        sa.Column('creator_id', sa.Integer(), nullable=False),
        sa.ForeignKeyConstraint(['participant_id'], ['participant.id']),
        sa.ForeignKeyConstraint(['creator_id'], ['users.id']),
        sa.PrimaryKeyConstraint('id'),
    )
    op.create_index(
        op.f('ix_public_profile_slug'),
        'public_profile',
        ['slug'],
        unique=True,
    )


def downgrade() -> None:
    op.drop_index(op.f('ix_public_profile_slug'), table_name='public_profile')
    op.drop_table('public_profile')
    op.drop_column('participant', 'badge')
