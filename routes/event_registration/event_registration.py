from typing import Annotated

from fastapi import APIRouter, BackgroundTasks, Depends, Query, Request
from sqlalchemy.orm import Session
from starlette.responses import Response

from db.schemas.event_form_field.event_form_field import (
    EventFieldsOrderSchema,
    EventFormFieldCreateSchema,
)
from db.schemas.event_registration.event_registration import (
    EventRegistrationCreateSchema,
)
from dependencies.dependencies import authorized_only, get_db
from routes.event_registration.event_registration_service import (
    EventRegistrationService,
)
from urls import URLs
from utils.rate_limit import make_rate_limit

event_registration = APIRouter(
    prefix=URLs.event_registration_prefix.value,
    tags=URLs.event_registration_tags.value,
)

# публичный приём заявок: не чаще 10 запросов с одного IP в минуту
event_registration_rate_limit = Depends(
    make_rate_limit("event_registration", limit=10, window_seconds=60)
)

# публичная проверка статуса заявки: не чаще 20 запросов с одного IP в минуту
# (защита от перебора почт по мероприятиям)
registration_check_rate_limit = Depends(
    make_rate_limit("registration_check", limit=20, window_seconds=60)
)


# --- манифест формы -------------------------------------------------------

@event_registration.get(URLs.get_form_fields.value)
def get_form_fields(
    event_id: Annotated[int, Query()],
    db: Session = Depends(get_db),
):
    service = EventRegistrationService(db)
    return service.list_fields(event_id)


@event_registration.post(URLs.create_form_field.value)
def create_form_field(
    response: Response,
    data: EventFormFieldCreateSchema,
    token: str = Depends(authorized_only),
    db: Session = Depends(get_db),
):
    service = EventRegistrationService(db)
    return service.create_field(response, token, data)


@event_registration.patch(URLs.update_form_field.value)
def update_form_field(
    response: Response,
    data: EventFormFieldCreateSchema,
    field_id: Annotated[int, Query()],
    token: str = Depends(authorized_only),
    db: Session = Depends(get_db),
):
    service = EventRegistrationService(db)
    return service.update_field(response, token, data, field_id)


@event_registration.delete(URLs.delete_form_field.value)
def delete_form_field(
    response: Response,
    field_id: Annotated[int, Query()],
    token: str = Depends(authorized_only),
    db: Session = Depends(get_db),
):
    service = EventRegistrationService(db)
    return service.delete_field(response, token, field_id)


# порядок полей: перетаскивание стрелками в конструкторе формы
@event_registration.patch(URLs.update_fields_order.value)
def update_fields_order(
    response: Response,
    data: EventFieldsOrderSchema,
    token: str = Depends(authorized_only),
    db: Session = Depends(get_db),
):
    service = EventRegistrationService(db)
    return service.reorder_fields(response, token, data)


# --- заявки ---------------------------------------------------------------

# Публичный приём заявки: гость, rate-limit + Turnstile на сервере.
@event_registration.post(URLs.create_registration.value, dependencies=[event_registration_rate_limit])
async def create_registration(
    request: Request,
    event_id: Annotated[int, Query()],
    data: EventRegistrationCreateSchema,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db),
):
    service = EventRegistrationService(db)
    return await service.register(request, event_id, data, background_tasks)


@event_registration.get(URLs.get_registrations.value)
def get_registrations(
    response: Response,
    event_id: Annotated[int, Query()],
    status: Annotated[str | None, Query()] = None,
    token: str = Depends(authorized_only),
    db: Session = Depends(get_db),
):
    service = EventRegistrationService(db)
    return service.list_registrations(response, token, event_id, status)


@event_registration.patch(URLs.update_registration_status.value)
async def update_registration_status(
    response: Response,
    registration_id: Annotated[int, Query()],
    status: Annotated[str, Query()],
    background_tasks: BackgroundTasks,
    token: str = Depends(authorized_only),
    db: Session = Depends(get_db),
):
    service = EventRegistrationService(db)
    return await service.set_status(
        response, token, registration_id, status, background_tasks
    )


@event_registration.delete(URLs.delete_registration.value)
def delete_registration(
    response: Response,
    registration_id: Annotated[int, Query()],
    token: str = Depends(authorized_only),
    db: Session = Depends(get_db),
):
    service = EventRegistrationService(db)
    return service.delete_registration(response, token, registration_id)


# выгрузка заявок в Excel (по умолчанию — только подтверждённые)
@event_registration.get(URLs.export_registrations.value)
def export_registrations(
    response: Response,
    event_id: Annotated[int, Query()],
    status: Annotated[str | None, Query()] = "confirmed",
    token: str = Depends(authorized_only),
    db: Session = Depends(get_db),
):
    service = EventRegistrationService(db)
    payload = service.export_registrations(response, token, event_id, status)

    export = Response(
        content=payload,
        media_type=(
            "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
        ),
        headers={
            "Content-Disposition": (
                f'attachment; filename="registrations_{event_id}.xlsx"'
            )
        },
    )
    # заголовки, выставленные сервисом при проверке токена, переносим
    for key, value in response.raw_headers:
        if key.lower() not in {b"content-length", b"content-type"}:
            export.headers[key.decode()] = value.decode()
    return export


# --- публичная проверка заявки (без входа) -------------------------------

@event_registration.get(
    URLs.public_registration_events.value,
    dependencies=[registration_check_rate_limit],
)
def public_registration_events(db: Session = Depends(get_db)):
    service = EventRegistrationService(db)
    return service.public_events()


@event_registration.get(
    URLs.check_registration_status.value,
    dependencies=[registration_check_rate_limit],
)
def check_registration_status(
    event_id: Annotated[int, Query()],
    email: Annotated[str, Query()],
    db: Session = Depends(get_db),
):
    service = EventRegistrationService(db)
    return service.check_status(event_id, email)
