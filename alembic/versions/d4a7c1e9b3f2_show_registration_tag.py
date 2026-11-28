"""show_registration_tag — бейдж «Публичная регистрация» на карточке

Revision ID: d4a7c1e9b3f2
Revises: c7e1d4a92f10
Create Date: 2026-11-28 14:00:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = 'd4a7c1e9b3f2'
down_revision: Union[str, None] = 'c7e1d4a92f10'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # показывать ли на карточке бейдж «Публичная регистрация»;
    # по умолчанию включён, создатель мероприятия может отключить
    op.add_column(
        'event',
        sa.Column(
            'show_registration_tag',
            sa.Boolean(),
            nullable=False,
            server_default='true',
        ),
    )


def downgrade() -> None:
    op.drop_column('event', 'show_registration_tag')
