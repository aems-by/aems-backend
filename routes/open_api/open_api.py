"""Открытые API доступны по заголовку ``X-API-Key`` (без cookie).

Документация для организаторов — страница портала /api-docs.
"""

from typing import Annotated

from fastapi import (
    APIRouter,
    BackgroundTasks,
    Depends,
    Header,
    HTTPException,
    Query,
)
from sqlalchemy.orm import Session
from starlette import status

from db.models.user import User
from db.schemas.event_registration.event_registration import (
    EventRegistrationCreateSchema,
)
from db.schemas.webhook.webhook import (
    WebhookCreateSchema,
    WebhookUpdateSchema,
)
from dependencies.dependencies import get_db
from managers.api_key_manager import ApiKeyManager
from routes.open_api.open_api_service import (
    OpenApiService,
    OpenRegistrationStatusSchema,
)
from urls import URLs
from utils.rate_limit import make_rate_limit

open_api = APIRouter(
    prefix=URLs.open_api_prefix.value, tags=URLs.open_api_tags.value
)

# один IP — не больше 120 запросов в минуту (перебор ключей тоже сдерживается)
open_api_rate_limit = Depends(
    make_rate_limit("open_api", limit=120, window_seconds=60)
)


def api_key_user(
    db: Session = Depends(get_db),
    x_api_key: Annotated[str | None, Header(alias="X-API-Key")] = None,
) -> User:
    """Пользователь по ключу из заголовка X-API-Key (или 401)."""
    user_db = ApiKeyManager(db).authenticate(x_api_key)
    if not user_db:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail={"error": "invalid api key"},
        )
    return user_db


# --- служебное -----------------------------------------------------------


@open_api.get(URLs.open_me.value)
async def open_me(
    user_db: User = Depends(api_key_user),
    db: Session = Depends(get_db),
    _rate_limit=open_api_rate_limit,
) -> dict:
    return OpenApiService(db).me(user_db)


@open_api.get(URLs.open_meta.value)
async def open_meta(
    user_db: User = Depends(api_key_user),
    db: Session = Depends(get_db),
    _rate_limit=open_api_rate_limit,
) -> dict:
    """Справочники: статусы заявок, типы номинаций, события вебхуков."""
    return OpenApiService(db).meta(user_db)


@open_api.get(URLs.open_stats.value)
async def open_stats(
    user_db: User = Depends(api_key_user),
    db: Session = Depends(get_db),
    _rate_limit=open_api_rate_limit,
) -> dict:
    """Сводка: мероприятия, заявки, участники, вебхуки."""
    return OpenApiService(db).stats(user_db)


# --- мероприятия ---------------------------------------------------------


@open_api.get(URLs.open_events.value)
async def open_events(
    user_db: User = Depends(api_key_user),
    db: Session = Depends(get_db),
    _rate_limit=open_api_rate_limit,
) -> list[dict]:
    return OpenApiService(db).list_events(user_db)


@open_api.get(URLs.open_event_by_id.value)
async def open_event(
    event_id: int,
    user_db: User = Depends(api_key_user),
    db: Session = Depends(get_db),
    _rate_limit=open_api_rate_limit,
) -> dict:
    return OpenApiService(db).get_event(user_db, event_id)


@open_api.get(URLs.open_event_nominations.value)
async def open_event_nominations(
    event_id: int,
    user_db: User = Depends(api_key_user),
    db: Session = Depends(get_db),
    _rate_limit=open_api_rate_limit,
) -> list[dict]:
    """Номинации мероприятия: тип, число участников и команд."""
    return OpenApiService(db).list_nominations(user_db, event_id)


@open_api.get(URLs.open_event_teams.value)
async def open_event_teams(
    event_id: int,
    user_db: User = Depends(api_key_user),
    db: Session = Depends(get_db),
    _rate_limit=open_api_rate_limit,
) -> list[dict]:
    """Команды мероприятия с участниками и номинациями."""
    return OpenApiService(db).list_event_teams(user_db, event_id)


@open_api.get(URLs.open_event_participants.value)
async def open_event_participants(
    event_id: int,
    user_db: User = Depends(api_key_user),
    db: Session = Depends(get_db),
    _rate_limit=open_api_rate_limit,
) -> list[dict]:
    """Участники мероприятия (уникальные, с номинациями и командами)."""
    return OpenApiService(db).list_event_participants(user_db, event_id)


@open_api.get(URLs.open_event_standings.value)
async def open_event_standings(
    event_id: int,
    user_db: User = Depends(api_key_user),
    db: Session = Depends(get_db),
    _rate_limit=open_api_rate_limit,
) -> dict:
    """Итоговые результаты по всем номинациям мероприятия."""
    return OpenApiService(db).get_standings(user_db, event_id)


# --- заявки --------------------------------------------------------------


@open_api.get(URLs.open_event_registrations.value)
async def open_event_registrations(
    event_id: int,
    reg_status: Annotated[str | None, Query()] = None,
    user_db: User = Depends(api_key_user),
    db: Session = Depends(get_db),
    _rate_limit=open_api_rate_limit,
) -> list[dict]:
    return OpenApiService(db).list_registrations(
        user_db, event_id, reg_status
    )


@open_api.post(URLs.open_event_registrations.value, status_code=201)
async def open_create_registration(
    event_id: int,
    data: EventRegistrationCreateSchema,
    background_tasks: BackgroundTasks,
    user_db: User = Depends(api_key_user),
    db: Session = Depends(get_db),
    _rate_limit=open_api_rate_limit,
) -> dict:
    """Приём заявки по API-ключу (капча не требуется)."""
    return await OpenApiService(db).create_registration(
        user_db, event_id, data, background_tasks
    )


@open_api.get(URLs.open_registrations.value)
async def open_registrations(
    event_id: Annotated[int | None, Query()] = None,
    reg_status: Annotated[str | None, Query()] = None,
    email: Annotated[str | None, Query()] = None,
    offset: Annotated[int, Query(ge=0)] = 0,
    limit: Annotated[int, Query(ge=1, le=1000)] = 100,
    user_db: User = Depends(api_key_user),
    db: Session = Depends(get_db),
    _rate_limit=open_api_rate_limit,
) -> list[dict]:
    """Заявки по всем видимым мероприятиям (фильтры: event_id, status, email)."""
    return OpenApiService(db).list_registrations_across_events(
        user_db, event_id, reg_status, email, offset, limit
    )


@open_api.get(URLs.open_registration_by_id.value)
async def open_registration(
    registration_id: int,
    user_db: User = Depends(api_key_user),
    db: Session = Depends(get_db),
    _rate_limit=open_api_rate_limit,
) -> dict:
    return OpenApiService(db).get_registration(user_db, registration_id)


@open_api.patch(URLs.open_registration_status.value)
async def open_set_registration_status(
    registration_id: int,
    data: OpenRegistrationStatusSchema,
    background_tasks: BackgroundTasks,
    user_db: User = Depends(api_key_user),
    db: Session = Depends(get_db),
    _rate_limit=open_api_rate_limit,
) -> dict:
    """Смена статуса заявки: new | confirmed | rejected."""
    return await OpenApiService(db).set_registration_status(
        user_db, registration_id, data.status, background_tasks
    )


@open_api.delete(URLs.open_registration_by_id.value)
async def open_delete_registration(
    registration_id: int,
    user_db: User = Depends(api_key_user),
    db: Session = Depends(get_db),
    _rate_limit=open_api_rate_limit,
) -> dict:
    return OpenApiService(db).delete_registration(user_db, registration_id)


# --- участники и сертификаты ---------------------------------------------


@open_api.get(URLs.open_participants.value)
async def open_participants(
    email: Annotated[str | None, Query()] = None,
    offset: Annotated[int, Query(ge=0)] = 0,
    limit: Annotated[int, Query(ge=1, le=1000)] = 100,
    user_db: User = Depends(api_key_user),
    db: Session = Depends(get_db),
    _rate_limit=open_api_rate_limit,
) -> list[dict]:
    """Участники организатора (фильтр по email, пагинация)."""
    return OpenApiService(db).list_participants(
        user_db, email, offset, limit
    )


@open_api.get(URLs.open_participant_by_id.value)
async def open_participant(
    participant_id: int,
    user_db: User = Depends(api_key_user),
    db: Session = Depends(get_db),
    _rate_limit=open_api_rate_limit,
) -> dict:
    """Карточка участника со статистикой участия в мероприятиях."""
    return OpenApiService(db).get_participant(user_db, participant_id)


@open_api.get(URLs.open_participant_certificates.value)
async def open_participant_certificates(
    participant_id: int,
    user_db: User = Depends(api_key_user),
    db: Session = Depends(get_db),
    _rate_limit=open_api_rate_limit,
) -> list[dict]:
    return OpenApiService(db).list_participant_certificates(
        user_db, participant_id
    )


@open_api.get(URLs.open_certificates.value)
async def open_certificates(
    event_name: Annotated[str | None, Query()] = None,
    user_db: User = Depends(api_key_user),
    db: Session = Depends(get_db),
    _rate_limit=open_api_rate_limit,
) -> list[dict]:
    """Сертификаты видимых мероприятий (фильтр по названию события)."""
    return OpenApiService(db).list_certificates(user_db, event_name)


# --- вебхуки (управление подписками по API-ключу) -------------------------


@open_api.get(URLs.open_webhooks.value)
async def open_webhooks(
    user_db: User = Depends(api_key_user),
    db: Session = Depends(get_db),
    _rate_limit=open_api_rate_limit,
) -> list[dict]:
    return OpenApiService(db).list_webhooks(user_db)


@open_api.post(URLs.open_webhooks.value, status_code=201)
async def open_create_webhook(
    data: WebhookCreateSchema,
    user_db: User = Depends(api_key_user),
    db: Session = Depends(get_db),
    _rate_limit=open_api_rate_limit,
) -> dict:
    return OpenApiService(db).create_webhook(user_db, data)


@open_api.patch(URLs.open_webhook_by_id.value)
async def open_update_webhook(
    webhook_id: int,
    data: WebhookUpdateSchema,
    user_db: User = Depends(api_key_user),
    db: Session = Depends(get_db),
    _rate_limit=open_api_rate_limit,
) -> dict:
    return OpenApiService(db).update_webhook(user_db, webhook_id, data)


@open_api.post(URLs.open_webhook_rotate.value)
async def open_rotate_webhook(
    webhook_id: int,
    user_db: User = Depends(api_key_user),
    db: Session = Depends(get_db),
    _rate_limit=open_api_rate_limit,
) -> dict:
    """Перевыпуск секрета подписи вебхука."""
    return OpenApiService(db).rotate_webhook(user_db, webhook_id)


@open_api.delete(URLs.open_webhook_by_id.value, status_code=204)
async def open_delete_webhook(
    webhook_id: int,
    user_db: User = Depends(api_key_user),
    db: Session = Depends(get_db),
    _rate_limit=open_api_rate_limit,
) -> None:
    OpenApiService(db).delete_webhook(user_db, webhook_id)
