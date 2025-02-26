import datetime

import dateutil.utils
from passlib.context import CryptContext
from sqlalchemy import desc, cast, Date, Integer, String
from sqlalchemy.orm import Session

from config import get_settings
from db.models.verification_token import VerificationToken

settings = get_settings()


def create_verification_token_db(db: Session, hashed_token: str, participant_id: int):
    verification_token = VerificationToken(
        verification_token=hashed_token,
        expiration_date=datetime.datetime.now(tz=datetime.timezone.utc)
        + datetime.timedelta(days=settings.verification_token_expiration_time_days),
        participant_id=participant_id,
    )
    db.add(verification_token)
    db.commit()


def get_verification_token_by_participant_id_db(db: Session, participant_id: int) -> VerificationToken:
    token_db = (
        db.query(VerificationToken)
        .filter(cast(VerificationToken.participant_id, Integer) == int(participant_id))
        .order_by(desc(VerificationToken.id))
        .first()
    )

    return token_db


def delete_participants_verification_tokens_db(db: Session, participant_id: int):
    tokens_db = db.query(VerificationToken).filter(VerificationToken.participant_id == participant_id).all()

    for token_db in tokens_db:
        db.delete(token_db)

    db.commit()


def delete_verification_token_db(db: Session, token_id: int):
    token_db = (
        db.query(VerificationToken)
        .filter(cast(VerificationToken.id, Integer) == int(token_id))
        .first()
    )
    db.delete(token_db)
    db.commit()


def clear_verification_tokens_db(db: Session, participant_id: int):
    token_db = (
        db.query(VerificationToken)
        .filter(cast(VerificationToken.participant_id, Integer) == int(participant_id))
        .all()
    )

    if token_db:
        db.delete(token_db)
        db.commit()
