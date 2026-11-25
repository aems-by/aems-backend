from typing import Annotated

from fastapi import APIRouter, BackgroundTasks, Depends, Query
from sqlalchemy.orm import Session
from starlette.responses import Response

from db.schemas.appeal.appeal_create import AppealCreateSchema, AppealReplySchema
from db.schemas.appeal.appeal_get import AppealEventSchema, AppealSchema
from dependencies.dependencies import authorized_only, get_db, optional_token
from routes.appeal.appeal_service import AppealService
from urls import URLs

appeal = APIRouter(prefix=URLs.appeal_prefix.value, tags=URLs.appeal_tags.value)


# Публичный приём обращений (форма «Обращение» на фронте).
# Если пользователь авторизован — обращение привязывается к его аккаунту.
@appeal.post(URLs.create_appeal.value)
async def create_appeal(
    data: AppealCreateSchema,
    background_tasks: BackgroundTasks,
    token: Annotated[str | None, Depends(optional_token)] = None,
    db: Session = Depends(get_db),
) -> dict:
    service = AppealService(db)
    return await service.create(data, background_tasks, token)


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
@appeal.post(URLs.reply_appeal.value)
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


# --- «Мои обращения» (обычный пользователь) -------------------------------

@appeal.get(URLs.get_my_appeals.value)
async def get_my_appeals(
    response: Response,
    token: str = Depends(authorized_only),
    db: Session = Depends(get_db),
) -> list[AppealSchema]:
    service = AppealService(db)
    return service.my_list(response, token)


@appeal.get(URLs.get_my_appeal_by_id.value)
async def get_my_appeal_by_id(
    response: Response,
    appeal_id: Annotated[int, Query()],
    token: str = Depends(authorized_only),
    db: Session = Depends(get_db),
) -> AppealSchema:
    service = AppealService(db)
    return service.my_get(response, token, appeal_id)


# Ответ автора внутри своего обращения.
@appeal.post(URLs.my_reply_appeal.value)
async def my_reply_to_appeal(
    response: Response,
    appeal_id: Annotated[int, Query()],
    data: AppealReplySchema,
    background_tasks: BackgroundTasks,
    token: str = Depends(authorized_only),
    db: Session = Depends(get_db),
) -> AppealSchema:
    service = AppealService(db)
    return await service.my_reply(
        response, token, appeal_id, data.text, background_tasks
    )


# Автор закрывает своё обращение.
@appeal.post(URLs.my_close_appeal.value)
async def my_close_appeal(
    response: Response,
    appeal_id: Annotated[int, Query()],
    token: str = Depends(authorized_only),
    db: Session = Depends(get_db),
) -> AppealSchema:
    service = AppealService(db)
    return service.my_close(response, token, appeal_id)
