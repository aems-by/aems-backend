"""Подписки пользователя на события портала (вебхуки)."""

import json

from sqlalchemy.orm import Session
from starlette.responses import Response

from db.schemas.webhook.webhook import (
    WebhookCreateSchema,
    WebhookSchema,
    WebhookUpdateSchema,
)
from managers.token import TokenManager
from managers.webhook_manager import WebhookManager


class WebhookService:
    def __init__(self, db: Session):
        self.__db = db
        self.__token_manager = TokenManager(db)
        self.__webhook_manager = WebhookManager(db)

    def list(self, response: Response, token: str) -> list[WebhookSchema]:
        user_id = self.__user_id(response, token)
        return [
            self.__serialize(webhook_db)
            for webhook_db in self.__webhook_manager.list_by_user(user_id)
        ]

    def create(
        self, response: Response, token: str, data: WebhookCreateSchema
    ) -> WebhookSchema:
        user_id = self.__user_id(response, token)
        webhook_db = self.__webhook_manager.create(
            user_id, data.url, data.events
        )
        return self.__serialize(webhook_db)

    def update(
        self,
        response: Response,
        token: str,
        webhook_id: int,
        data: WebhookUpdateSchema,
    ) -> WebhookSchema:
        user_id = self.__user_id(response, token)
        webhook_db = self.__webhook_manager.update(
            user_id,
            webhook_id,
            url=data.url,
            events=data.events,
            is_active=data.is_active,
        )
        return self.__serialize(webhook_db)

    def rotate(
        self, response: Response, token: str, webhook_id: int
    ) -> WebhookSchema:
        user_id = self.__user_id(response, token)
        webhook_db = self.__webhook_manager.rotate_secret(
            user_id, webhook_id
        )
        return self.__serialize(webhook_db)

    def delete(
        self, response: Response, token: str, webhook_id: int
    ) -> dict:
        user_id = self.__user_id(response, token)
        self.__webhook_manager.delete(user_id, webhook_id)
        return {"message": "webhook deleted"}

    # --- служебное -------------------------------------------------------

    def __user_id(self, response: Response, token: str) -> int:
        return self.__token_manager.decode_token(token, response).user_id

    @staticmethod
    def __serialize(webhook_db) -> WebhookSchema:
        try:
            events = json.loads(webhook_db.events or "[]")
        except ValueError:
            events = []
        return WebhookSchema(
            id=webhook_db.id,
            url=webhook_db.url,
            events=events,
            is_active=webhook_db.is_active,
            secret=webhook_db.secret,
            created_at=webhook_db.created_at,
            last_status=webhook_db.last_status,
            last_delivered_at=webhook_db.last_delivered_at,
            last_error=webhook_db.last_error,
        )
