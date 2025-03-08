from typing import Annotated

from fastapi import APIRouter, Depends, Query, UploadFile, Form, BackgroundTasks
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import Session
from starlette.responses import Response

from db.schemas.event.event_by_id import EventWithNominationsSchema
from dependencies.dependencies import get_db, authorized_only
from routes.event.events_service import EventsService
from urls import URLs

events = APIRouter(prefix=URLs.event_prefix.value, tags=URLs.event.event_tags.value)


@events.get(URLs.get_event_by_id.value)
async def get_event_by_id(
    event_id: Annotated[int, Query()],
    db: AsyncSession = Depends(get_db),
) -> EventWithNominationsSchema:
    service = EventsService(db)
    return await service.get_by_id(event_id)


@events.get(
    URLs.get_event_with_nominations.value,
)
async def get_events_with_nominations(
    levels: Annotated[list[str], Query()],
    event_name_chars: Annotated[str | None, Query()] = None,
    published: Annotated[bool | None, Query()] = None,
    offset: Annotated[int, Query(gte=0)] = 0,
    limit: Annotated[int, Query(lt=50, gt=0)] = 49,
    db: AsyncSession = Depends(get_db),
) -> list[EventWithNominationsSchema]:
    service = EventsService(db)
    return await service.get_with_nominations(
        published, event_name_chars, levels, offset, limit
    )


@events.get(URLs.get_all_events_judged_nominations.value)
async def get_all_events_judged_nominations(
    response: Response,
    event_id: Annotated[int, Query()],
    token: str = Depends(authorized_only),
    db: AsyncSession = Depends(get_db),
):
    service = EventsService(db)
    return await service.get_all_events_judged_nominations(event_id, response, token)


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
    db: AsyncSession = Depends(get_db),
) -> dict[str, list[EventWithNominationsSchema]]:
    service = EventsService(db)
    return await service.get_events_related_to_date(
        published, event_name_chars, levels, date, offset, limit
    )


@events.get(
    URLs.get_event_with_nominations_by_owner.value,
)
async def get_event_with_nominations_by_owner(
    response: Response,
    levels: Annotated[list[str], Query()],
    event_name_chars: Annotated[str | None, Query()] = None,
    is_owner: Annotated[bool | None, Query()] = None,
    published: Annotated[bool | None, Query()] = None,
    offset: Annotated[int, Query(gte=0)] = 0,
    limit: Annotated[int, Query(lt=50, gt=0)] = 49,
    token: str = Depends(authorized_only),
    db: AsyncSession = Depends(get_db),
) -> list[EventWithNominationsSchema]:
    service = EventsService(db)
    return await service.get_with_nominations_by_owner(
        response, token, is_owner, published, event_name_chars, levels, offset, limit
    )


@events.get(URLs.get_event_teams_not_related.value)
async def get_event_teams_not_related(
    response: Response,
    event_id: Annotated[int, Query()],
    offset: Annotated[int, Query(gte=0)] = 0,
    limit: Annotated[int, Query(lt=50, gt=0)] = 49,
    token: str = Depends(authorized_only),
    db: AsyncSession = Depends(get_db),
):
    service = EventsService(db)
    return await service.get_event_teams_not_related(response, token, event_id, offset, limit)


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
    db: AsyncSession = Depends(get_db),
) -> list[EventWithNominationsSchema]:
    service = EventsService(db)
    return await service.get_with_nominations_by_judge_in_command(
        response, token, published, event_name_chars, levels, offset, limit
    )


@events.get(
    URLs.get_event_with_nominations_and_team_participants.value,
)
async def get_event_with_nominations_and_team_participants(
    response: Response,
    event_id: Annotated[int, Query()],
    token: str = Depends(authorized_only),
    db: AsyncSession = Depends(get_db),
):
    service = EventsService(db)
    return await service.get_event_with_nominations_and_team_participants(
        response, token, event_id
    )


@events.get(URLs.get_event_with_team_participants.value)
async def get_event_with_team_participants(
    response: Response,
    event_id: Annotated[int, Query()],
    token: str = Depends(authorized_only),
    db: AsyncSession = Depends(get_db),
):
    service = EventsService(db)
    return await service.get_event_with_team_participants(response, token, event_id)


@events.post(URLs.event.value)
async def create_event(
    response: Response,
    logo: UploadFile,
    rules: UploadFile,
    background_tasks: BackgroundTasks,
    event_data: str = Form(...),
    token: str = Depends(authorized_only),
    db: AsyncSession = Depends(get_db),
) -> dict[str, str]:
    service = EventsService(db)
    return await service.create(
        response, token, background_tasks, event_data, logo, rules
    )


@events.patch(URLs.event.value)
async def update_event(
    response: Response,
    event_data: str = Form(...),
    token: str = Depends(authorized_only),
    db: AsyncSession = Depends(get_db),
) -> dict[str, str]:
    service = EventsService(db)
    return await service.update(response, token, event_data)


@events.post(URLs.update_logo.value)
async def update_logo(
    response: Response,
    logo: UploadFile,
    background_tasks: BackgroundTasks,
    event_id: str = Form(...),
    token: str = Depends(authorized_only),
    db: AsyncSession = Depends(get_db),
):
    service = EventsService(db)
    return await service.update_logo(response, token, event_id, logo, background_tasks)


@events.post(URLs.update_rules.value)
async def update_rules(
    response: Response,
    rules: UploadFile,
    background_tasks: BackgroundTasks,
    event_id: str = Form(...),
    token: str = Depends(authorized_only),
    db: AsyncSession = Depends(get_db),
):
    service = EventsService(db)
    return await service.update_rules(
        response, token, event_id, rules, background_tasks
    )


@events.post(URLs.upload_event_photos.value)
async def upload_event_photos(
    response: Response,
    photos: list[UploadFile],
    event_id: Annotated[int, Query()],
    token: str = Depends(authorized_only),
    db: AsyncSession = Depends(get_db)
):
    service = EventsService(db)
    return await service.upload_event_photos(
        response, token, event_id, photos
    )


@events.get(URLs.get_event_photos.value)
async def get_event_photos(
    event_id: int,     
    db: AsyncSession = Depends(get_db),    
):
    service = EventsService(db)
    return await service.get_event_photos(event_id)


@events.delete(URLs.delete_event_photos.value)
async def delete_event_photos(
    response: Response,
    background_tasks: BackgroundTasks,
    photos: Annotated[list[str], Query()],
    event_id: Annotated[int, Query()],
    token: str = Depends(authorized_only),
    db: AsyncSession = Depends(get_db)    
):
    service = EventsService(db)
    return await service.delete_event_photos(response, token, event_id, photos, background_tasks)


@events.delete(URLs.delete_event.value)
async def delete_event(
    response: Response,
    event_id: int,
    token: str = Depends(authorized_only),
    db: AsyncSession = Depends(get_db),
):
    service = EventsService(db)
    return await service.delete_event(response, token, event_id)
