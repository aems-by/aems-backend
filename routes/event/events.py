from time import time
from typing import Annotated

from fastapi import APIRouter, Depends, Query, UploadFile
from sqlalchemy.orm import Session
from starlette.responses import Response

from db.schemas.event.event_by_id import EventWithNominationsSchema
from db.schemas.event.event_create import EventCreateSchema
from db.schemas.event.event_update import EventUpdateSchema
from dependencies.dependencies import get_db, authorized_only
from routes.event.events_service import EventsService
from urls import URLs

events = APIRouter(prefix=URLs.event_prefix.value, tags=URLs.event.event_tags.value)


@events.get(URLs.get_event_by_id.value)
async def get_event_by_id(
    event_id: Annotated[int, Query()],
    db: Session = Depends(get_db),
) -> EventWithNominationsSchema:
    service = EventsService(db)
    return service.get_by_id(event_id)


@events.get(URLs.get_event_with_nominations.value)
async def get_events_with_nominations(
    offset: Annotated[int, Query(gte=0)] = 0,
    limit: Annotated[int, Query(lt=50, gt=0)] = 49,
    db: Session = Depends(get_db),
) -> list[EventWithNominationsSchema]:
    service = EventsService(db)
    return service.get_with_nominations(offset, limit)


@events.post(URLs.event.value)
async def create_event(
    response: Response,
    event: EventCreateSchema,
    logo: UploadFile,
    rules: UploadFile,
    token: str = Depends(authorized_only),
    db: Session = Depends(get_db),
) -> dict[str, str]:
    service = EventsService(db)
    return await service.create(response, token, event, logo, rules)


@events.patch(URLs.event.value)
async def update_event(
    response: Response,
    event_data: EventUpdateSchema,
    token: str = Depends(authorized_only),
    db: Session = Depends(get_db),
) -> dict[str, str]:
    service = EventsService(db)
    return service.update(response, token, event_data)


@events.post("/file")
async def upload_file(file: UploadFile):
    filename = file.filename
    print(filename)
    with open(f"static/images/image{str(time()).split('.')[0]}.png", "wb") as image:
        image.write(await file.read())
    return "test"
