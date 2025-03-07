from typing import Annotated

from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession
from starlette.responses import Response

from db.schemas.nomination_event.nomination_event import NominationEventSchema
from dependencies.dependencies import authorized_only, get_db
from routes.team_nomination_event.team_nomination_event_service import (
    TeamNominationEventService,
)
from urls import URLs

team_nomination_event = APIRouter(
    prefix=URLs.team_nomination_event_prefix.value,
    tags=URLs.team_nomination_event_tags.value,
)


@team_nomination_event.get(URLs.team_nomination_event.value)
async def list_teams_nomination_event(
    response: Response,
    nomination_event: NominationEventSchema = Depends(),
    token: str = Depends(authorized_only),
    db: AsyncSession = Depends(get_db),
):
    service = TeamNominationEventService(db)
    return await service.list_teams_nomination_event(response, token, nomination_event)


@team_nomination_event.delete(URLs.team_nomination_event.value)
async def delete_team_from_nomination_event(
    response: Response,
    team_id: Annotated[int, Query()],
    nomination_event: NominationEventSchema = Depends(),
    token: str = Depends(authorized_only),
    db: AsyncSession = Depends(get_db),
):
    service = TeamNominationEventService(db)
    return await service.delete_team_from_nomination_event(
        response, token, team_id, nomination_event
    )
