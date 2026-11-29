from datetime import datetime
from typing import cast

from sqlalchemy import ColumnElement
from sqlalchemy.orm import Session

from db.models.api_key import ApiKey


def get_api_key_by_user_db(db: Session, user_id: int) -> ApiKey | None:
    return (
        db.query(ApiKey)
        .filter(cast("ColumnElement[bool]", ApiKey.user_id == user_id))
        .first()
    )


def get_api_key_by_key_db(db: Session, api_key: str) -> ApiKey | None:
    return (
        db.query(ApiKey)
        .filter(cast("ColumnElement[bool]", ApiKey.api_key == api_key))
        .first()
    )


def create_api_key_db(db: Session, user_id: int, api_key: str) -> ApiKey:
    api_key_db = ApiKey(user_id=user_id, api_key=api_key)
    db.add(api_key_db)
    db.commit()
    db.refresh(api_key_db)
    return api_key_db


def delete_api_key_by_user_db(db: Session, user_id: int) -> None:
    db.query(ApiKey).filter(
        cast("ColumnElement[bool]", ApiKey.user_id == user_id)
    ).delete(synchronize_session=False)
    db.commit()


def touch_api_key_db(db: Session, api_key_db: ApiKey) -> None:
    """Фиксирует последнее использование ключа (для «последний раз: …»)."""
    api_key_db.last_used_at = datetime.utcnow()
    db.commit()
