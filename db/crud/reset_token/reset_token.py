import datetime

from sqlalchemy import desc, cast, Integer, select
from sqlalchemy.orm import Session
from sqlalchemy.ext.asyncio import AsyncSession

from config import get_settings
from db.models.reset_token import ResetToken

settings = get_settings()


async def create_reset_token_db(db: AsyncSession, hashed_token: str, user_id: int):
    reset_token = ResetToken(
        reset_token=hashed_token,
        expiration_date=datetime.datetime.now(tz=datetime.timezone.utc)
        + datetime.timedelta(days=settings.reset_token_expiration_time_days),
        user_id=user_id,
    )
    db.add(reset_token)
    await db.commit()


async def get_reset_token_by_user_id_db(db: AsyncSession, user_id: int) -> ResetToken:
    result = (select(ResetToken)
        .filter(cast(ResetToken.user_id, Integer) == int(user_id))
        .order_by(desc(ResetToken.id))
        )
    token_db = await db.execute(result)

    return token_db.scalars().first()


async def delete_users_reset_tokens_db(db: AsyncSession, user_id: int):
    res = select(ResetToken).filter(ResetToken.user_id == user_id)
    tokens_db = await db.execute(res)
    tokens = tokens_db.scalars().all()

    for token_db in tokens:
        await db.delete(token_db)

    await db.commit()


async def delete_reset_token_db(db: AsyncSession, token_id: int):
    result = await db.execute(select(ResetToken)
              .filter(cast(ResetToken.id, Integer) == int(token_id)))
    token_db = result.scalars().first()
    await db.delete(token_db)
    await db.commit()


def clear_user_tokens_db(db: Session, user_id: int):
    token_db = (
        db.query(ResetToken)
        .filter(cast(ResetToken.user_id, Integer) == int(user_id))
        .all()
    )

    if token_db:
        db.delete(token_db)
        db.commit()
