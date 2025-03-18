from typing import Annotated

from fastapi import APIRouter, Depends, Body, Query
from sqlalchemy.ext.asyncio import AsyncSession
from starlette.responses import Response

from db.schemas.nomination_event.criteria_nomination_event import (
    CriteriaNominationEventSchema,
)
from db.schemas.nomination_event.nomination_event import NominationEventSchema
from db.schemas.nomination_event.olympyc_nomination_event import (
    OlympicNominationEventSchema,
)
from db.schemas.nomination_event.swiss_nomination_event import SwissNominationEventSchema
from db.schemas.nomination_event.time_nomination_event import TimeNominationEventSchema
from db.schemas.team.team import TeamSchema
from dependencies.dependencies import authorized_only, get_db
from routes.tournaments.tournaments_service import TournamentService
from urls import URLs

tournaments = APIRouter(
    prefix=URLs.tournaments_prefix.value, tags=URLs.tournaments_tags.value
)


@tournaments.get(URLs.get_finish_time.value)
async def get_finish_time(
    event_id: Annotated[int, Query()],
    nomination_id: Annotated[int, Query()],
    db: AsyncSession = Depends(get_db),
):
    service = TournamentService(db)
    return await service.get_finish_time(event_id, nomination_id)


@tournaments.get(URLs.get_groups_of_tournament.value)
async def get_groups_of_tournament(
    response: Response,
    nomination_event: OlympicNominationEventSchema = Depends(),
    token: str = Depends(authorized_only),
    db: AsyncSession = Depends(get_db),
):
    service = TournamentService(db)
    return await service.get_groups_of_tournament(response, token, nomination_event)


@tournaments.post(URLs.start_group_stage.value)
async def start_group_stage(
    response: Response,
    nomination_event: NominationEventSchema,
    group_count: int = Body(gt=0),
    token: str = Depends(authorized_only),
    db: AsyncSession = Depends(get_db),
):
    service = TournamentService(db)
    return await service.start_group_stage(response, token, group_count, nomination_event)


@tournaments.post(URLs.finish_group_stage.value)
async def finish_group_stage(
    response: Response,
    nomination_event: NominationEventSchema,
    token: str = Depends(authorized_only),
    db: AsyncSession = Depends(get_db),
):
    service = TournamentService(db)
    return await service.finish_group_stage(response, token, nomination_event)


@tournaments.post(URLs.start_play_off_stage.value)
async def start_play_off_stage(
    response: Response,
    nomination_event: OlympicNominationEventSchema,
    teams: list[TeamSchema],
    token: str = Depends(authorized_only),
    db: AsyncSession = Depends(get_db),
):
    service = TournamentService(db)
    return await service.start_play_off_tournament(response, token, nomination_event, teams)


@tournaments.post(URLs.finish_play_off_stage.value)
async def finish_play_off_stage(
    response: Response,
    nomination_event: OlympicNominationEventSchema,
    token: str = Depends(authorized_only),
    db: AsyncSession = Depends(get_db),
):
    service = TournamentService(db)
    return await service.finish_play_off_stage(response, token, nomination_event)


@tournaments.post(URLs.start_time_stage.value)
async def start_time_stage(
    response: Response,
    nomination_event: TimeNominationEventSchema,
    token: str = Depends(authorized_only),
    db: AsyncSession = Depends(get_db),
):
    service = TournamentService(db)
    return await service.start_time_tournament(response, token, nomination_event)


@tournaments.post(URLs.finish_time_stage.value)
async def finish_time_stage(
    response: Response,
    nomination_event: TimeNominationEventSchema,
    token: str = Depends(authorized_only),
    db: AsyncSession = Depends(get_db),
):
    service = TournamentService(db)
    return await service.finish_time_tournament(response, token, nomination_event)


@tournaments.post(URLs.start_criteria_stage.value)
async def start_criteria_stage(
    response: Response,
    nomination_event: CriteriaNominationEventSchema,
    token: str = Depends(authorized_only),
    db: AsyncSession = Depends(get_db),
):
    service = TournamentService(db)
    return await service.start_criteria_tournament(response, token, nomination_event)


@tournaments.post(URLs.finish_criteria_stage.value)
async def finish_criteria_stage(
    response: Response,
    nomination_event: CriteriaNominationEventSchema,
    token: str = Depends(authorized_only),
    db: AsyncSession = Depends(get_db),
):
    service = TournamentService(db)
    return await service.finish_criteria_tournament(response, token, nomination_event)


@tournaments.post(URLs.start_swiss_stage.value)
async def start_swiss_stage(
    response: Response,
    nomination_event: SwissNominationEventSchema,
    rounds_count: int = Body(gt=0),
    token: str = Depends(authorized_only),
    db: AsyncSession = Depends(get_db),
):
    service = TournamentService(db)
    return await service.start_swiss_stage(response, token, nomination_event, rounds_count)


@tournaments.post(URLs.finish_swiss_stage.value)
async def finish_swiss_stage(
    response: Response,
    nomination_event: SwissNominationEventSchema,
    token: str = Depends(authorized_only),
    db: AsyncSession = Depends(get_db),
):
    service = TournamentService(db)
    return await service.finish_swiss_stage(response, token, nomination_event)
