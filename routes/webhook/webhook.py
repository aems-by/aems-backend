from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from starlette.responses import Response

from db.schemas.webhook.webhook import (
    WebhookCreateSchema,
    WebhookSchema,
    WebhookUpdateSchema,
)
from dependencies.dependencies import authorized_only, get_db
from routes.webhook.webhook_service import WebhookService
from urls import URLs

webhook = APIRouter(
    prefix=URLs.webhook_prefix.value, tags=URLs.webhook_tags.value
)


@webhook.get(URLs.webhook_list.value)
async def list_webhooks(
    response: Response,
    token: str = Depends(authorized_only),
    db: Session = Depends(get_db),
) -> list[WebhookSchema]:
    return WebhookService(db).list(response, token)


@webhook.post(URLs.webhook_create.value, status_code=201)
async def create_webhook(
    response: Response,
    data: WebhookCreateSchema,
    token: str = Depends(authorized_only),
    db: Session = Depends(get_db),
) -> WebhookSchema:
    return WebhookService(db).create(response, token, data)


@webhook.patch(URLs.webhook_item.value)
async def update_webhook(
    response: Response,
    webhook_id: int,
    data: WebhookUpdateSchema,
    token: str = Depends(authorized_only),
    db: Session = Depends(get_db),
) -> WebhookSchema:
    return WebhookService(db).update(response, token, webhook_id, data)


@webhook.post(URLs.webhook_rotate.value)
async def rotate_webhook_secret(
    response: Response,
    webhook_id: int,
    token: str = Depends(authorized_only),
    db: Session = Depends(get_db),
) -> WebhookSchema:
    return WebhookService(db).rotate(response, token, webhook_id)


@webhook.delete(URLs.webhook_item.value)
async def delete_webhook(
    response: Response,
    webhook_id: int,
    token: str = Depends(authorized_only),
    db: Session = Depends(get_db),
) -> dict:
    return WebhookService(db).delete(response, token, webhook_id)
