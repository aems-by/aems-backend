from typing import Annotated

from fastapi import APIRouter, Depends, Query, Request, UploadFile, Form, BackgroundTasks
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


@events.get(
    URLs.get_event_with_nominations.value,
)
async def get_events_with_nominations(
    levels: Annotated[list[str], Query()],
    event_name_chars: Annotated[str | None, Query()] = None,
    published: Annotated[bool | None, Query()] = None,
    offset: Annotated[int, Query(gte=0)] = 0,
    limit: Annotated[int, Query(lt=50, gt=0)] = 49,
    db: Session = Depends(get_db),
) -> list[EventWithNominationsSchema]:
    service = EventsService(db)
    return service.get_with_nominations(
        published, event_name_chars, levels, offset, limit
    )


@events.get(URLs.get_all_events_judged_nominations.value)
async def get_all_events_judged_nominations(
    response: Response,
    event_id: Annotated[int, Query()],
    token: str = Depends(authorized_only),
    db: Session = Depends(get_db),
):
    service = EventsService(db)
    return service.get_all_events_judged_nominations(event_id, response, token)


@events.get(
    URLs.get_events_related_to_date.value,
)
async def get_events_related_to_date(
    levels: Annotated[list[str], Query()],
    event_name_chars: Annotated[str | None, Query()] = None,
    published: Annotated[bool | None, Query()] = None,
    date: Annotated[str | None, Query()] = None,
    offset: Annotated[int, Query(gte=0)] = 0,
    limit: Annotated[int, Query(lt=50, gt=0)] = 49,
    db: Session = Depends(get_db),
) -> dict[str, list[EventWithNominationsSchema]]:
    service = EventsService(db)
    return service.get_events_related_to_date(
        published, event_name_chars, levels, date, offset, limit
    )


@events.get(
    URLs.get_event_with_nominations_by_owner.value,
)
async def get_event_with_nominations_by_owner(
    response: Response,
    request: Request,
    levels: Annotated[list[str], Query()],
    event_name_chars: Annotated[str | None, Query()] = None,
    is_owner: Annotated[bool | None, Query()] = None,
    published: Annotated[bool | None, Query()] = None,
    offset: Annotated[int, Query(gte=0)] = 0,
    limit: Annotated[int, Query(lt=50, gt=0)] = 49,
    token: str = Depends(authorized_only),
    db: Session = Depends(get_db),
) -> list[EventWithNominationsSchema]:
    service = EventsService(db)
    return service.get_with_nominations_by_owner(
        response,
        token,
        request,
        is_owner,
        published,
        event_name_chars,
        levels,
        offset,
        limit,
    )


@events.get(URLs.get_event_teams_not_related.value)
async def get_event_teams_not_related(
    response: Response,
    event_id: Annotated[int, Query()],
    offset: Annotated[int, Query(gte=0)] = 0,
    limit: Annotated[int, Query(lt=50, gt=0)] = 49,
    token: str = Depends(authorized_only),
    db: Session = Depends(get_db),
):
    service = EventsService(db)
    return service.get_event_teams_not_related(response, token, event_id, offset, limit)


@events.get(
    URLs.get_event_with_nominations_by_judge_in_command.value,
)
async def get_event_with_nominations_by_judge_in_command(
    response: Response,
    levels: Annotated[list[str], Query()],
    event_name_chars: Annotated[str | None, Query()] = None,
    published: Annotated[bool | None, Query()] = None,
    offset: Annotated[int, Query(gte=0)] = 0,
    limit: Annotated[int, Query(lt=50, gt=0)] = 49,
    token: str = Depends(authorized_only),
    db: Session = Depends(get_db),
) -> list[EventWithNominationsSchema]:
    service = EventsService(db)
    return service.get_with_nominations_by_judge_in_command(
        response, token, published, event_name_chars, levels, offset, limit
    )


@events.get(
    URLs.get_event_with_nominations_and_team_participants.value,
)
async def get_event_with_nominations_and_team_participants(
    response: Response,
    event_id: Annotated[int, Query()],
    token: str = Depends(authorized_only),
    db: Session = Depends(get_db),
):
    service = EventsService(db)
    return service.get_event_with_nominations_and_team_participants(
        response, token, event_id
    )


@events.get(URLs.get_event_with_team_participants.value)
async def get_event_with_team_participants(
    response: Response,
    event_id: Annotated[int, Query()],
    token: str = Depends(authorized_only),
    db: Session = Depends(get_db),
):
    service = EventsService(db)
    return service.get_event_with_team_participants(response, token, event_id)


@events.post(URLs.event.value)
async def create_event(
    response: Response,
    background_tasks: BackgroundTasks,
    logo: UploadFile,
    event_data: str = Form(...),
    # положение не нужно для мероприятия (event_type == "registration")
    rules: UploadFile | None = None,
    token: str = Depends(authorized_only),
    db: Session = Depends(get_db),
) -> dict[str, str]:
    service = EventsService(db)
    return await service.create(
        response, token, background_tasks, event_data, logo, rules
    )


@events.patch(URLs.event.value)
async def update_event(
    response: Response,
    request: Request,
    event_data: str = Form(...),
    token: str = Depends(authorized_only),
    db: Session = Depends(get_db),
) -> dict[str, str]:
    service = EventsService(db)
    return service.update(response, token, event_data, request)


@events.post(URLs.update_logo.value)
def update_logo(
    response: Response,
    request: Request,
    logo: UploadFile,
    background_tasks: BackgroundTasks,
    event_id: str = Form(...),
    token: str = Depends(authorized_only),
    db: Session = Depends(get_db),
):
    service = EventsService(db)
    return service.update_logo(
        response, token, event_id, logo, background_tasks, request
    )


@events.post(URLs.update_rules.value)
async def update_rules(
    response: Response,
    request: Request,
    rules: UploadFile,
    background_tasks: BackgroundTasks,
    event_id: str = Form(...),
    token: str = Depends(authorized_only),
    db: Session = Depends(get_db),
):
    service = EventsService(db)
    return await service.update_rules(
        response, token, event_id, rules, background_tasks, request
    )


@events.post(URLs.upload_event_photos.value)
async def upload_event_photos(
    response: Response,
    request: Request,
    photos: list[UploadFile],
    event_id: Annotated[int, Query()],
    token: str = Depends(authorized_only),
    db: Session = Depends(get_db)
):
    service = EventsService(db)
    return await service.upload_event_photos(
        response, token, event_id, photos, request
    )


@events.get(URLs.get_event_photos.value)
async def get_event_photos(
    event_id: int,     
    db: Session = Depends(get_db),    
):
    service = EventsService(db)
    return service.get_event_photos(event_id)


@events.delete(URLs.delete_event_photos.value)
async def delete_event_photos(
    response: Response,
    request: Request,
    background_tasks: BackgroundTasks,
    photos: Annotated[list[str], Query()],
    event_id: Annotated[int, Query()],
    token: str = Depends(authorized_only),
    db: Session = Depends(get_db)    
):
    service = EventsService(db)
    return service.delete_event_photos(
        response, token, event_id, photos, background_tasks, request
    )


@events.delete(URLs.delete_event.value)
async def delete_event(
    response: Response,
    request: Request,
    event_id: int,
    token: str = Depends(authorized_only),
    db: Session = Depends(get_db),
):
    service = EventsService(db)
    return service.delete_event(response, token, event_id, request)
