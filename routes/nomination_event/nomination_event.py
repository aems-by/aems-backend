from typing import Annotated

from sqlalchemy.ext.asyncio import AsyncSession

from db.schemas.criteria.criteria_create import CriteriaCreateSchema

from fastapi import APIRouter, Depends, Query, BackgroundTasks
from sqlalchemy.ext.asyncio import AsyncSession
from starlette.responses import Response

from db.schemas.nomination_event.append_nomination_event_criteria import (
    AppendNominationEventCriteriaSchema,
)
from db.schemas.nomination_event.append_nomination_event_group import (
    AppendNominationEventGroupSchema,
)
from db.schemas.nomination_event.append_nomination_event_olympic import (
    AppendNominationEventOlympicSchema,
)
from db.schemas.nomination_event.append_nomination_event_swiss import AppendNominationEventSwissSchema
from db.schemas.nomination_event.append_nomination_event_time import (
    AppendNominationEventTimeSchema,
)
from db.schemas.nomination_event.nomination_event import NominationEventSchema
from db.schemas.nomination_event.nomination_event_type import NominationEventType
from db.schemas.nomination_event.update_nomination_event_by_id_schema import (
    NominationEventByIdUpdateSchema,
)
from dependencies.dependencies import authorized_only, get_db
from routes.nomination_event.nomination_event_service import NominationEventService
from urls import URLs

nomination_event = APIRouter(
    prefix=URLs.nomination_event_prefix.value, tags=URLs.nomination_event_tags.value
)


@nomination_event.get(URLs.nominations_event_participant_count.value)
async def get_nominations_event_participant_count(
    response: Response,
    event_id: Annotated[int, Query()],
    token: str = Depends(authorized_only),
    db: AsyncSession = Depends(get_db),
):
    service = NominationEventService(db)
    return await service.get_nominations_event_participant_count(response, token, event_id)


@nomination_event.get(URLs.nominations_events_teams_participants.value)
async def get_nominations_events_teams_participants(
    response: Response,
    offset: Annotated[int, Query(gte=0, lt=50)] = 0,
    limit: Annotated[int, Query(lt=50, gt=0)] = 10,
    token: str = Depends(authorized_only),
    db: AsyncSession = Depends(get_db),
):
    service = NominationEventService(db)

    return await service.get_nominations_events_teams_participants(
        response, token, offset, limit
    )


@nomination_event.get(URLs.teams_participants_by_nomination_event_id.value)
async def get_teams_participants_by_nomination_event_id(
    response: Response,
    related: Annotated[bool, Query()],
    event_id: Annotated[int, Query()],
    nomination_id: Annotated[int, Query()],
    team_id: Annotated[int, Query()] = None,
    kind: NominationEventType = NominationEventType.olympic,
    token: str = Depends(authorized_only),
    db: AsyncSession = Depends(get_db),
):
    service = NominationEventService(db)
    return await service.teams_participants_by_nomination_event_id(
        response, token, related, event_id, nomination_id, team_id, kind
    )


@nomination_event.get(URLs.nomination_event_info_by_nomination_event_id.value)
async def get_nomination_event_info_by_nomination_event_id(
    event_id: Annotated[int, Query()],
    nomination_id: Annotated[int, Query()],
    db: AsyncSession = Depends(get_db),
):
    service = NominationEventService(db)
    return await service.get_nomination_event_info(event_id, nomination_id)


@nomination_event.patch(URLs.nomination_event_info_by_nomination_event_id.value)
async def update_nomination_event_info_by_nomination_event_id(
    response: Response,
    event_id: Annotated[int, Query()],
    nomination_id: Annotated[int, Query()],
    nomination_event_update_data: NominationEventByIdUpdateSchema,
    token: str = Depends(authorized_only),
    db: AsyncSession = Depends(get_db),
):
    service = NominationEventService(db)
    return await service.update_nomination_event_info(
        response, token, event_id, nomination_id, nomination_event_update_data
    )


@nomination_event.patch(URLs.update_criteria_in_nomination.value)
async def update_criteria_in_nomination(
    response: Response,
    nomination_id: Annotated[int, Query()],
    event_id: Annotated[int, Query()],
    criteria: list[CriteriaCreateSchema],
    token: str = Depends(authorized_only),
    db: AsyncSession = Depends(get_db),
):
    service = NominationEventService(db)
    return await service.update_criteria_in_nomination(
        response, token, nomination_id, event_id, criteria
    )


@nomination_event.patch(URLs.edit_number_of_race_rounds.value)
async def edit_number_of_race_rounds(
    response: Response,
    nomination_id: Annotated[int, Query()],
    event_id: Annotated[int, Query()],
    race_rounds_num: Annotated[int, Query()],
    token: str = Depends(authorized_only),
    db: AsyncSession = Depends(get_db),
):
    service = NominationEventService(db)
    return await service.edit_number_of_race_rounds(
        response, token, nomination_id, event_id, race_rounds_num
    )


@nomination_event.post(URLs.append_nomination_for_event_time.value)
async def append_nomination_for_event_time(
    response: Response,
    nomination_event_data: AppendNominationEventTimeSchema,
    token: str = Depends(authorized_only),
    db: AsyncSession = Depends(get_db),
):
    service = NominationEventService(db)
    return await service.append_nomination_for_event(
        response, token, nomination_event_data, NominationEventType.time
    )


@nomination_event.post(URLs.append_nomination_for_event_criteria.value)
async def append_nomination_for_event_criteria(
    response: Response,
    nomination_event_data: AppendNominationEventCriteriaSchema,
    token: str = Depends(authorized_only),
    db: AsyncSession = Depends(get_db),
):
    service = NominationEventService(db)
    return await service.append_nomination_for_event(
        response, token, nomination_event_data, NominationEventType.criteria
    )


@nomination_event.post(URLs.append_nomination_for_event_group.value)
async def append_nomination_for_event_group(
    response: Response,
    nomination_event_data: AppendNominationEventGroupSchema,
    token: str = Depends(authorized_only),
    db: AsyncSession = Depends(get_db),
):
    service = NominationEventService(db)
    return await service.append_nomination_for_event(
        response, token, nomination_event_data, NominationEventType.group
    )


@nomination_event.post(URLs.append_nomination_for_event_olympic.value)
async def append_nomination_for_event_olympic(
    response: Response,
    nomination_event_data: AppendNominationEventOlympicSchema,
    token: str = Depends(authorized_only),
    db: AsyncSession = Depends(get_db),
):
    service = NominationEventService(db)
    return await service.append_nomination_for_event(
        response, token, nomination_event_data, NominationEventType.olympic
    )


@nomination_event.post(URLs.append_nomination_for_event_swiss.value)
async def append_nomination_for_event_swiss(
    response: Response,
    nomination_event_data: AppendNominationEventSwissSchema,
    token: str = Depends(authorized_only),
    db: AsyncSession = Depends(get_db),
):
    service = NominationEventService(db)
    return await service.append_nomination_for_event(
        response, token, nomination_event_data, NominationEventType.swiss
    )


@nomination_event.delete(URLs.delete_nomination_from_event.value)
async def delete_nomination_from_event(
    response: Response,
    nomination_event_data: NominationEventSchema,
    token: str = Depends(authorized_only),
    db: AsyncSession = Depends(get_db),
):
    service = NominationEventService(db)
    return await service.delete_nomination_from_event(response, token, nomination_event_data)


@nomination_event.post(URLs.close_registration.value)
async def close_registration(
    response: Response,
    nomination_event_data: NominationEventSchema,
    token: str = Depends(authorized_only),
    db: AsyncSession = Depends(get_db),
):
    service = NominationEventService(db)
    return await service.close_registration(response, token, nomination_event_data)


@nomination_event.post(URLs.open_registration.value)
async def open_registration(
    response: Response,
    nomination_event_data: NominationEventSchema,
    token: str = Depends(authorized_only),
    db: AsyncSession = Depends(get_db),
):
    service = NominationEventService(db)
    return await service.open_registration(response, token, nomination_event_data)


@nomination_event.get(URLs.get_nomination_event_protocol.value)
async def get_nomination_event_protocol(
    background_tasks: BackgroundTasks,
    event_id: Annotated[int, Query()],
    nomination_id: Annotated[int, Query()],
    db: AsyncSession = Depends(get_db),
):
    service = NominationEventService(db)
    return await service.get_nomination_event_protocol(background_tasks, event_id, nomination_id)


@nomination_event.get(URLs.get_teams_participants_excel_by_nomination_event_id.value)
async def get_teams_participants_excel_by_nomination_event_id(
    background_tasks: BackgroundTasks,
    response: Response,
    event_id: Annotated[int, Query()],
    nomination_id: Annotated[int, Query()],
    kind: NominationEventType = NominationEventType.olympic,
    token: str = Depends(authorized_only),
    db: AsyncSession = Depends(get_db)
):
    service = NominationEventService(db)
    return await service.teams_participants_excel_by_nomination_event_id(
        background_tasks, response, token, event_id, nomination_id, kind
    )


@nomination_event.get(URLs.get_nomination_event_excel_protocol.value)
async def get_nomination_event_excel_protocol(
    background_tasks: BackgroundTasks,
    event_id: Annotated[int, Query()],
    nomination_id: Annotated[int, Query()],
    db: AsyncSession = Depends(get_db)
):
    service = NominationEventService(db)
    return await service.get_nomination_event_excel_protocol(background_tasks, event_id, nomination_id)
