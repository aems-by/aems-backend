from typing import Annotated

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session
from starlette.responses import Response

from db.schemas.organizer.organizer_create import OrganizerCreateSchema
from db.schemas.organizer.organizer_get import OrganizerGetSchema
from db.schemas.organizer.organizer_update import OrganizerUpdateSchema
from dependencies.dependencies import get_db, authorized_only
from routes.organizer.organizer_service import OrganizersService
from urls import URLs

organizers = APIRouter(
    prefix=URLs.organizer_prefix.value, tags=URLs.organizer_tags.value
)


@organizers.get(URLs.organizer.value)
async def get_organizers(
    response: Response,
    offset: Annotated[int, Query(gte=0, lt=50)] = 0,
    limit: Annotated[int, Query(lt=50, gt=0)] = 10,
    token: str = Depends(authorized_only),
    db: Session = Depends(get_db),
) -> list[OrganizerGetSchema]:
    service = OrganizersService(db)
    return await service.list(response, token, offset, limit)


@organizers.get(URLs.get_organizers_related_to_event.value)
async def get_organizers_related_to_event(
    event_id: Annotated[int, Query()],
    db: Session = Depends(get_db),
) -> list[OrganizerGetSchema]:
    service = OrganizersService(db)
    return await service.get_organizers_related_to_event(event_id)


@organizers.get(URLs.get_organizers_not_related_to_event.value)
async def get_organizers_not_related_to_event(
    event_id: Annotated[int, Query()],
    offset: Annotated[int, Query(gte=0, lt=50)] = 0,
    limit: Annotated[int, Query(lt=50, gt=0)] = 10,
    db: Session = Depends(get_db),
) -> list[OrganizerGetSchema]:
    service = OrganizersService(db)
    return await service.get_organizers_not_related_to_event(event_id, offset, limit)


@organizers.get(URLs.get_organizers_related_to_event_starts_with.value)
async def get_organizers_related_to_event_starts_with(
    event_id: Annotated[int, Query()],
    title: Annotated[str, Query()],
    db: Session = Depends(get_db),
) -> list[OrganizerGetSchema]:
    service = OrganizersService(db)
    return await service.get_organizers_related_to_event_starts_with(
        event_id, title
    )


@organizers.get(URLs.get_organizers_not_related_to_event_starts_with.value)
async def get_organizers_not_related_to_event_starts_with(
    event_id: Annotated[int, Query()],
    title: Annotated[str, Query()],
    offset: Annotated[int, Query(gte=0, lt=50)] = 0,
    limit: Annotated[int, Query(lt=50, gt=0)] = 10,
    db: Session = Depends(get_db),
) -> list[OrganizerGetSchema]:
    service = OrganizersService(db)
    return await service.get_organizers_not_related_to_event_starts_with(
        event_id, title, offset, limit
    )


@organizers.get(URLs.get_organizers_in_system_starts_with.value)
async def get_organizers_in_system_starts_with(
    title: Annotated[str, Query()],
    offset: Annotated[int, Query(gte=0, lt=50)] = 0,
    limit: Annotated[int, Query(lt=50, gt=0)] = 10,
    db: Session = Depends(get_db),
) -> list[OrganizerGetSchema]:
    service = OrganizersService(db)
    return await service.get_organizers_in_system_starts_with(
        title, offset, limit
    )


@organizers.post(URLs.organizer.value)
async def create_organizer(
    response: Response,
    organizer_data: OrganizerCreateSchema,
    token: str = Depends(authorized_only),
    db: Session = Depends(get_db),
) -> dict[str, str]:
    service = OrganizersService(db)
    return await service.create(response, token, organizer_data)


@organizers.put(URLs.organizer.value)
async def update_organizer(
    response: Response,
    organizer_data: OrganizerUpdateSchema,
    token: str = Depends(authorized_only),
    db: Session = Depends(get_db),
) -> dict[str, str]:
    service = OrganizersService(db)
    return await service.update(response, token, organizer_data)
