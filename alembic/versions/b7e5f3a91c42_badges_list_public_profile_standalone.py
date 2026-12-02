"""participant.badges — несколько бейджей; public_profile — отдельная сущность

Revision ID: b7e5f3a91c42
Revises: f3a1c9d27b45
Create Date: 2026-12-01 22:30:00.000000

"""
import json
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = 'b7e5f3a91c42'
down_revision: Union[str, None] = 'f3a1c9d27b45'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    bind = op.get_bind()

    # 1) participant.badge (строка) → participant.badges (список JSON)
    bind.execute(sa.text(
        "ALTER TABLE participant RENAME COLUMN badge TO badges"
    ))
    # старый default '' (varchar) мешает смене типа — снимаем его
    bind.execute(sa.text(
        "ALTER TABLE participant ALTER COLUMN badges DROP DEFAULT"
    ))
    bind.execute(sa.text(
        "ALTER TABLE participant ALTER COLUMN badges TYPE JSON USING "
        "CASE WHEN badges = '' OR badges IS NULL THEN '[]'::json "
        "ELSE json_build_array(badges) END"
    ))
    bind.execute(sa.text(
        "ALTER TABLE participant ALTER COLUMN badges SET DEFAULT '[]'"
    ))

    # 2) public_profile становится отдельной сущностью:
    #    шапка (имя, фото, бейджи) + контент-блоки вместо
    #    привязки к участнику и полей title/bio/metrics
    op.add_column(
        'public_profile', sa.Column('name', sa.String(), nullable=True)
    )
    op.add_column(
        'public_profile', sa.Column('photo_path', sa.String(), nullable=True)
    )
    op.add_column(
        'public_profile',
        sa.Column('badges', sa.JSON(), nullable=False, server_default='[]'),
    )
    op.add_column(
        'public_profile',
        sa.Column('content', sa.JSON(), nullable=False, server_default='[]'),
    )

    # перенос существующих данных: имя и фото — от участника,
    # title/bio/metrics — в контент-блоки
    rows = bind.execute(sa.text(
        "SELECT id, participant_id, title, bio, metrics FROM public_profile"
    )).fetchall()
    for row in rows:
        participant = bind.execute(
            sa.text(
                "SELECT first_name, second_name, third_name, photo_path "
                "FROM participant WHERE id = :id"
            ),
            {"id": row.participant_id},
        ).first()

        name = ""
        photo_path = None
        if participant:
            name = " ".join(
                part
                for part in (
                    participant.second_name,
                    participant.first_name,
                    participant.third_name,
                )
                if part
            )
            photo_path = participant.photo_path
        if not name:
            name = row.title or ""

        metrics = row.metrics
        if isinstance(metrics, str):
            metrics = json.loads(metrics or "[]")

        content = []
        if (row.title or "") or (row.bio or ""):
            content.append({
                "type": "text",
                "title": row.title or "",
                "body": row.bio or "",
            })
        if metrics:
            content.append({
                "type": "metrics",
                "title": "",
                "items": metrics,
            })

        bind.execute(
            sa.text(
                "UPDATE public_profile SET "
                "name = :name, photo_path = :photo_path, "
                "content = CAST(:content AS JSON) "
                "WHERE id = :id"
            ),
            {
                "name": name,
                "photo_path": photo_path,
                "content": json.dumps(content),
                "id": row.id,
            },
        )

    op.alter_column('public_profile', 'name', nullable=False)

    op.drop_column('public_profile', 'metrics')
    op.drop_column('public_profile', 'bio')
    op.drop_column('public_profile', 'title')
    # FK на участника уходит вместе с колонкой
    op.drop_column('public_profile', 'participant_id')


def downgrade() -> None:
    bind = op.get_bind()

    # participant.badges (JSON) → participant.badge (строка)
    bind.execute(sa.text(
        "ALTER TABLE participant RENAME COLUMN badges TO badge"
    ))
    bind.execute(sa.text(
        "ALTER TABLE participant ALTER COLUMN badge TYPE VARCHAR "
        "USING COALESCE(badge->>0, '')"
    ))
    bind.execute(sa.text(
        "ALTER TABLE participant ALTER COLUMN badge SET DEFAULT ''"
    ))

    # public_profile: возвращаем старую структуру
    op.add_column(
        'public_profile', sa.Column('participant_id', sa.Integer(), nullable=True)
    )
    op.add_column(
        'public_profile', sa.Column('title', sa.String(), nullable=True)
    )
    op.add_column(
        'public_profile', sa.Column('bio', sa.Text(), nullable=True)
    )
    op.add_column(
        'public_profile',
        sa.Column('metrics', sa.JSON(), nullable=False, server_default='[]'),
    )
    op.execute(sa.text(
        "UPDATE public_profile SET title = name WHERE title IS NULL"
    ))
    op.drop_column('public_profile', 'content')
    op.drop_column('public_profile', 'badges')
    op.drop_column('public_profile', 'photo_path')
    op.drop_column('public_profile', 'name')
