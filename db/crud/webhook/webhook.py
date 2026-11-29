from datetime import datetime
from typing import cast

from sqlalchemy import ColumnElement
from sqlalchemy.orm import Session

from db.models.webhook import Webhook


def get_webhooks_by_user_db(db: Session, user_id: int) -> list[Webhook]:
    return (
        db.query(Webhook)
        .filter(cast("ColumnElement[bool]", Webhook.user_id == user_id))
        .order_by(Webhook.id)
        .all()
    )


def get_webhook_db(db: Session, webhook_id: int) -> Webhook | None:
    return (
        db.query(Webhook)
        .filter(cast("ColumnElement[bool]", Webhook.id == webhook_id))
        .first()
    )


def create_webhook_db(
    db: Session, user_id: int, url: str, secret: str, events: str
) -> Webhook:
    webhook_db = Webhook(
        user_id=user_id, url=url, secret=secret, events=events
    )
    db.add(webhook_db)
    db.commit()
    db.refresh(webhook_db)
    return webhook_db


def delete_webhook_db(db: Session, webhook_db: Webhook) -> None:
    db.delete(webhook_db)
    db.commit()


def save_webhook_db(db: Session, webhook_db: Webhook) -> Webhook:
    db.commit()
    db.refresh(webhook_db)
    return webhook_db


def set_webhook_delivery_db(
    db: Session, webhook_db: Webhook, status: int | None, error: str | None
) -> None:
    """Сохраняет результат последней попытки доставки."""
    webhook_db.last_status = status
    webhook_db.last_delivered_at = datetime.utcnow()
    webhook_db.last_error = error
    db.commit()
