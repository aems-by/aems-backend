from typing import cast
from sqlalchemy import ColumnElement
from sqlalchemy.orm import Session

from db.models.token import Token
from db.schemas.token.token_database import TokenDatabaseSchema


def save_token_db(db: Session, token: str, user_id: int) -> TokenDatabaseSchema:
    token_db = Token(token=token, owner_id=user_id)
    db.add(token_db)
    db.commit()
    db.refresh(token_db)
    return token_db


def delete_token_db(db: Session, token_db: type(Token)):
    db.delete(token_db)
    db.commit()


def get_token_db(db: Session, token: str) -> type(Token):
    token_db = (
        db.query(Token)
        .filter(cast("ColumnElement[bool]", Token.token == token))
        .first()
    )
    return token_db


def delete_tokens_by_user_id_db(db: Session, user_id: int) -> None:
    """Удаляет все активные сессии пользователя (например, при блокировке)."""
    db.query(Token).filter(Token.owner_id == user_id).delete(
        synchronize_session=False
    )
    db.commit()
