import datetime

import dateutil.utils
from passlib.context import CryptContext
from sqlalchemy import desc, cast, Date, Integer, String
from sqlalchemy.orm import Session

from config import get_settings
from db.models.reset_token import ResetToken

settings = get_settings()


def create_reset_token_db(db: Session, hashed_token: str, user_id: int):
    reset_token = ResetToken(
        reset_token=hashed_token,
        expiration_date=datetime.datetime.now(tz=datetime.timezone.utc)
                + datetime.timedelta(days=settings.reset_token_expiration_time_days),
        user_id=user_id
    )
    db.add(reset_token)
    db.commit()


def get_reset_token_by_user_id_db(db: Session, user_id: int) -> ResetToken:
    token_db = (
        db.query(ResetToken)
        .filter(cast(ResetToken.user_id, Integer) == int(user_id))
        .order_by(
            desc(ResetToken.id)
        )
        .first()
    )

    return token_db


def delete_users_reset_tokens_db(db: Session, user_id: int):
    tokens_db = (
        db.query(ResetToken)
        .filter(ResetToken.user_id == user_id)
        .all()
    )
    
    for token_db in tokens_db:
        db.delete(token_db)

    db.commit()


def delete_reset_token_db(db: Session, token_id: int):
    token_db = (
        db.query(ResetToken)
        .filter(cast(ResetToken.id, Integer) == int(token_id))
        .first()
    )
    db.delete(token_db)
    db.commit()


def clear_user_tokens_db(db: Session, user_id: int):
    token_db = (
        db.query(ResetToken)
        .filter(cast(ResetToken.user_id, Integer) == int(user_id))
        .all()
    )

    if token_db:
        db.delete(token_db)
        db.commit()
