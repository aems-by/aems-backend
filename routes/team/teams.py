from typing import Annotated

from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession
from starlette.responses import Response

from db.schemas.team.team_create import TeamCreateSchema
from db.schemas.team.team_update import TeamUpdateSchema
from db.schemas.team_participant.team_participant import TeamParticipantsSchema
from dependencies.dependencies import get_db, authorized_only
from routes.team.teams_service import TeamsService
from urls import URLs

teams = APIRouter(prefix=URLs.team_prefix.value, tags=URLs.team_tags.value)


@teams.post(URLs.teams.value)
async def create_team(
    response: Response,
    team: TeamCreateSchema,
    token: str = Depends(authorized_only),
    db: AsyncSession = Depends(get_db),
) -> dict[str, str]:
    service = TeamsService(db)
    return await service.create_team(response, token, team)


@teams.get(URLs.get_team_by_id.value)
async def get_team_by_id(
    response: Response,
    team_id: Annotated[int, Query()],
    token: str = Depends(authorized_only),
    db: AsyncSession = Depends(get_db),
) -> list[TeamParticipantsSchema]:
    service = TeamsService(db)
    return await service.get_by_id(response, token, team_id)


@teams.get(URLs.teams.value)
async def get_teams(
    response: Response,
    offset: Annotated[int, Query(gte=0, lt=50)] = 0,
    limit: Annotated[int, Query(lt=50, gt=0)] = 10,
    token: str = Depends(authorized_only),
    db: AsyncSession = Depends(get_db),
) -> list[TeamParticipantsSchema]:
    service = TeamsService(db)
    return await service.list_by_owner(response, token, offset, limit)


@teams.put(URLs.teams.value)
async def update_team(
    response: Response,
    team_data: TeamUpdateSchema,
    token: str = Depends(authorized_only),
    db: AsyncSession = Depends(get_db),
):
    service = TeamsService(db)
    return await service.update(response, token, team_data)


@teams.delete(URLs.delete_event_team_not_related.value)
async def delete_event_team_not_related(
    response: Response,
    team_id: int,
    token: str = Depends(authorized_only),
    db: AsyncSession = Depends(get_db),
):
    service = TeamsService(db)
    return await service.delete_event_team_not_related(
        response, token, team_id
    )
