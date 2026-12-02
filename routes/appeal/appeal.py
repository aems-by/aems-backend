from typing import Annotated

from fastapi import APIRouter, BackgroundTasks, Depends, Query
from sqlalchemy.orm import Session
from starlette.responses import Response

from db.schemas.appeal.appeal_create import AppealCreateSchema, AppealReplySchema
from db.schemas.appeal.appeal_get import AppealEventSchema, AppealSchema
from dependencies.dependencies import authorized_only, get_db
from routes.appeal.appeal_service import AppealService
from urls import URLs
from utils.rate_limit import make_rate_limit

appeal = APIRouter(prefix=URLs.appeal_prefix.value, tags=URLs.appeal_tags.value)

# каждое обращение порождает письма (автору и организаторам) —
# ограничиваем частоту приёма, чтобы почту нельзя было затопить
appeal_create_rate_limit = Depends(
    make_rate_limit("appeal_create", limit=5, window_seconds=600)
)
# ответ адресата тоже уходит письмом автору обращения
appeal_reply_rate_limit = Depends(
    make_rate_limit("appeal_reply", limit=20, window_seconds=60)
)


# Публичный приём обращений (форма «Обращение» на фронте).
@appeal.post(URLs.create_appeal.value, dependencies=[appeal_create_rate_limit])
async def create_appeal(
    data: AppealCreateSchema,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db),
) -> dict:
    service = AppealService(db)
    return await service.create(data, background_tasks)


# Публичный справочник мероприятий для выбора получателя.
@appeal.get(URLs.get_appeal_events.value)
async def get_appeal_events(db: Session = Depends(get_db)) -> list[AppealEventSchema]:
    service = AppealService(db)
    return service.list_events()


# Список обращений видимых пользователю (admin -> администрация, judge -> свои мероприятия).
@appeal.get(URLs.get_appeals.value)
async def get_appeals(
    response: Response,
    token: str = Depends(authorized_only),
    db: Session = Depends(get_db),
) -> list[AppealSchema]:
    service = AppealService(db)
    return service.list(response, token)


@appeal.get(URLs.get_appeal_by_id.value)
async def get_appeal_by_id(
    response: Response,
    appeal_id: Annotated[int, Query()],
    token: str = Depends(authorized_only),
    db: Session = Depends(get_db),
) -> AppealSchema:
    service = AppealService(db)
    return service.get(response, token, appeal_id)


# Ответ адресата (администратора/организатора) на обращение.
@appeal.post(URLs.reply_appeal.value, dependencies=[appeal_reply_rate_limit])
async def reply_to_appeal(
    response: Response,
    appeal_id: Annotated[int, Query()],
    data: AppealReplySchema,
    background_tasks: BackgroundTasks,
    token: str = Depends(authorized_only),
    db: Session = Depends(get_db),
) -> AppealSchema:
    service = AppealService(db)
    return await service.reply(response, token, appeal_id, data.text, background_tasks)


# Закрытие обращения адресатом.
@appeal.post(URLs.close_appeal.value)
async def close_appeal(
    response: Response,
    appeal_id: Annotated[int, Query()],
    background_tasks: BackgroundTasks,
    token: str = Depends(authorized_only),
    db: Session = Depends(get_db),
) -> AppealSchema:
    service = AppealService(db)
    return await service.close(response, token, appeal_id, background_tasks)
