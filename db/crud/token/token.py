from typing import cast
from sqlalchemy import ColumnElement, select
from sqlalchemy.ext.asyncio import AsyncSession

from db.models.token import Token
from db.schemas.token.token_database import TokenDatabaseSchema


async def save_token_db(db: AsyncSession, token: str, user_id: int) -> TokenDatabaseSchema:
    token_db = Token(token=token, owner_id=user_id)
    db.add(token_db)
    await db.commit()
    await db.refresh(token_db)
    return token_db


async def delete_token_db(db: AsyncSession, token_db: type(Token)):
    await db.delete(token_db)
    await db.commit()


async def get_token_db(db: AsyncSession, token: str) -> type(Token):
    token_db = (
        await db.execute(select(Token)
        .filter(cast("ColumnElement[bool]", Token.token == token))
        )
    )
    return token_db.scalars().first()
