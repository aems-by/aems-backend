import datetime

from sqlalchemy import desc, cast, Integer, select
from sqlalchemy.ext.asyncio import AsyncSession

from config import get_settings
from db.models.verification_token import VerificationToken

settings = get_settings()


async def create_verification_token_db(db: AsyncSession, hashed_token: str, participant_id: int):
    verification_token = VerificationToken(
        verification_token=hashed_token,
        expiration_date=datetime.datetime.now(tz=datetime.timezone.utc)
        + datetime.timedelta(days=settings.verification_token_expiration_time_days),
        participant_id=participant_id,
    )
    db.add(verification_token)
    await db.commit()


async def get_verification_token_by_participant_id_db(db: AsyncSession, participant_id: int) -> VerificationToken:
    token_db = await db.execute(
        select(VerificationToken)
        .filter(cast(VerificationToken.participant_id, Integer) == int(participant_id))
        .order_by(desc(VerificationToken.id)
        )
    )

    return token_db.scalars().first()


async def delete_participants_verification_tokens_db(db: AsyncSession, participant_id: int):
    tokens_db = await db.execute(
        select(VerificationToken)
        .filter(cast(VerificationToken.participant_id, Integer) == int(participant_id))
    )
    tokens_db = tokens_db.scalars().all()

    for token_db in tokens_db:
        await db.delete(token_db)

    await db.commit()


async def delete_verification_token_db(db: AsyncSession, token_id: int):
    token_db = await db.execute(
        select(VerificationToken)
        .filter(cast(VerificationToken.id, Integer) == int(token_id))
    )
    token_db = token_db.scalars().first()
    await db.delete(token_db)
    await db.commit()
