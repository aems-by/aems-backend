"""Доставка вебхуков: POST на URL подписки с подписью HMAC-SHA256.

Формат подписи: ``X-AEMS-Signature: sha256=<hex>`` где hex — HMAC-SHA256
от тела запроса с секретом подписки. При недоступности endpoint'а
делается до 3 попыток с паузой, результат попытки сохраняется в
подписке (last_status / last_error) — его видно в настройках.
"""

import asyncio
import hashlib
import hmac
import json
import secrets
import uuid
from datetime import datetime, timezone

import httpx
from fastapi import BackgroundTasks, HTTPException
from sqlalchemy.orm import Session
from starlette import status

from db import database
from db.crud.webhook.webhook import (
    create_webhook_db,
    delete_webhook_db,
    get_webhook_db,
    get_webhooks_by_user_db,
    save_webhook_db,
    set_webhook_delivery_db,
)
from db.models.webhook import Webhook
from utils.ssrf import safe_url_error

_TIMEOUT_SECONDS = 10.0
_ATTEMPTS = 3
# паузы между попытками (секунды)
_BACKOFF_SECONDS = (1, 3)


class WebhookManager:
    def __init__(self, db: Session):
        self.__db = db

    # --- управление подписками ------------------------------------------

    def list_by_user(self, user_id: int) -> list[Webhook]:
        return get_webhooks_by_user_db(self.__db, user_id)

    def get_owned(self, user_id: int, webhook_id: int) -> Webhook:
        """Подписка пользователя (или 404 — чужие не видны)."""
        webhook_db = get_webhook_db(self.__db, webhook_id)
        if not webhook_db or webhook_db.user_id != user_id:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail={"error": "webhook not found"},
            )
        return webhook_db

    @staticmethod
    def generate_secret() -> str:
        return secrets.token_urlsafe(32)

    def create(self, user_id: int, url: str, events: list[str]) -> Webhook:
        return create_webhook_db(
            self.__db,
            user_id=user_id,
            url=url,
            secret=self.generate_secret(),
            events=json.dumps(events, ensure_ascii=False),
        )

    def update(
        self,
        user_id: int,
        webhook_id: int,
        url: str | None,
        events: list[str] | None,
        is_active: bool | None,
    ) -> Webhook:
        webhook_db = self.get_owned(user_id, webhook_id)
        if url is not None:
            webhook_db.url = url
        if events is not None:
            webhook_db.events = json.dumps(events, ensure_ascii=False)
        if is_active is not None:
            webhook_db.is_active = is_active
        return save_webhook_db(self.__db, webhook_db)

    def rotate_secret(self, user_id: int, webhook_id: int) -> Webhook:
        webhook_db = self.get_owned(user_id, webhook_id)
        webhook_db.secret = self.generate_secret()
        return save_webhook_db(self.__db, webhook_db)

    def delete(self, user_id: int, webhook_id: int) -> None:
        webhook_db = self.get_owned(user_id, webhook_id)
        delete_webhook_db(self.__db, webhook_db)

    # --- доставка --------------------------------------------------------

    @staticmethod
    def sign(secret: str, body: bytes) -> str:
        digest = hmac.new(secret.encode(), body, hashlib.sha256).hexdigest()
        return f"sha256={digest}"

    def dispatch(
        self,
        user_id: int,
        event_type: str,
        data: dict,
        background_tasks: BackgroundTasks,
    ) -> None:
        """Ставит доставку события в фон (вызывается из сервисов)."""
        for webhook_db in get_webhooks_by_user_db(self.__db, user_id):
            if not webhook_db.is_active:
                continue
            try:
                subscribed = json.loads(webhook_db.events or "[]")
            except ValueError:
                subscribed = []
            if event_type not in subscribed:
                continue
            background_tasks.add_task(
                self.deliver, webhook_db.id, event_type, data
            )

    @staticmethod
    async def deliver(webhook_id: int, event_type: str, data: dict) -> None:
        """POST с повторами; открывает свою сессию БД (фоновая задача)."""
        delivery_id = str(uuid.uuid4())
        payload = {
            "event": event_type,
            "delivery_id": delivery_id,
            "created_at": datetime.now(timezone.utc).isoformat(),
            "data": data,
        }
        body = json.dumps(payload, ensure_ascii=False).encode()

        db = database.SessionLocal()
        try:
            webhook_db = get_webhook_db(db, webhook_id)
            if not webhook_db or not webhook_db.is_active:
                return
            headers = {
                "Content-Type": "application/json",
                "User-Agent": "AEMS-Webhook/1.0",
                "X-AEMS-Event": event_type,
                "X-AEMS-Delivery": delivery_id,
                "X-AEMS-Signature": WebhookManager.sign(
                    webhook_db.secret, body
                ),
            }
            url = webhook_db.url
            last_status: int | None = None
            last_error: str | None = None

            # SSRF: URL мог измениться после создания (DNS-rebinding) —
            # проверяем адрес в момент отправки; редиректы не следуем.
            # getaddrinfo — синхронный DNS до нескольких секунд: в потоке,
            # чтобы не блокировать event loop
            url_error = await asyncio.to_thread(safe_url_error, url)
            if url_error is not None:
                set_webhook_delivery_db(db, webhook_db, None, url_error[:250])
                return

            for attempt in range(_ATTEMPTS):
                try:
                    async with httpx.AsyncClient(
                        timeout=_TIMEOUT_SECONDS,
                        follow_redirects=False,
                    ) as client:
                        response = await client.post(
                            url, content=body, headers=headers
                        )
                    last_status = response.status_code
                    last_error = (
                        None
                        if 200 <= response.status_code < 300
                        else f"HTTP {response.status_code}"
                    )
                    if last_error is None:
                        break
                except Exception as exc:  # сеть недоступна / таймаут
                    last_status = None
                    last_error = str(exc)[:250]
                if attempt < _ATTEMPTS - 1:
                    await asyncio.sleep(_BACKOFF_SECONDS[attempt])

            set_webhook_delivery_db(db, webhook_db, last_status, last_error)
        finally:
            db.close()
