"""event type (competition/registration), form fields, registrations

Revision ID: c7e1d4a92f10
Revises: b1f4a2c9d0e5
Create Date: 2026-11-28 12:00:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = 'c7e1d4a92f10'
down_revision: Union[str, None] = 'b1f4a2c9d0e5'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # тип события: "competition" (соревнование) | "registration" (мероприятие)
    op.add_column(
        'event',
        sa.Column('event_type', sa.String(), nullable=False, server_default='competition'),
    )
    # как принимать заявки: "auto" | "manual"
    op.add_column(
        'event',
        sa.Column('registration_mode', sa.String(), nullable=False, server_default='auto'),
    )
    # лимит мест; NULL — без лимита
    op.add_column(
        'event',
        sa.Column('capacity_limit', sa.Integer(), nullable=True),
    )

    op.create_table(
        'event_form_field',
        sa.Column('id', sa.Integer(), autoincrement=True, nullable=False),
        sa.Column('event_id', sa.Integer(), nullable=False),
        sa.Column('key', sa.String(), nullable=False),
        sa.Column('label', sa.String(), nullable=False),
        sa.Column('hint', sa.String(), nullable=True),
        sa.Column('field_type', sa.String(), nullable=False),
        sa.Column('required', sa.Boolean(), nullable=False),
        sa.Column('options', sa.Text(), nullable=True),
        sa.Column('sort_order', sa.Integer(), nullable=False),
        sa.Column('is_system', sa.Boolean(), nullable=False),
        sa.ForeignKeyConstraint(['event_id'], ['event.id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id'),
    )

    op.create_table(
        'event_registration',
        sa.Column('id', sa.Integer(), autoincrement=True, nullable=False),
        sa.Column('event_id', sa.Integer(), nullable=False),
        sa.Column('full_name', sa.String(), nullable=False),
        sa.Column('email', sa.String(), nullable=False),
        sa.Column('status', sa.String(), nullable=False),
        sa.Column('answers', sa.Text(), nullable=False),
        sa.Column('created_at', sa.DateTime(), nullable=False),
        sa.Column('updated_at', sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(['event_id'], ['event.id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id'),
        sa.UniqueConstraint('event_id', 'email', name='_event_id__email'),
    )


def downgrade() -> None:
    op.drop_table('event_registration')
    op.drop_table('event_form_field')
    op.drop_column('event', 'capacity_limit')
    op.drop_column('event', 'registration_mode')
    op.drop_column('event', 'event_type')
