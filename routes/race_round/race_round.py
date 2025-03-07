from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession
from starlette.responses import Response

from db.schemas.nomination_event.time_nomination_event import TimeNominationEventSchema
from db.schemas.race_round.race_round_create import RaceRoundSetSchema
from dependencies.dependencies import get_db, authorized_only
from routes.race_round.race_round_service import RaceRoundService
from urls import URLs

race_rounds = APIRouter(
    prefix=URLs.race_round_prefix.value, tags=URLs.race_round_tags.value
)


@race_rounds.get(URLs.race_round.value)
async def get_race_rounds(
    nomination_event: TimeNominationEventSchema = Depends(),
    db: AsyncSession = Depends(get_db),
):
    service = RaceRoundService(db)
    return await service.get_race_rounds(nomination_event)


@race_rounds.post(URLs.race_round.value)
async def set_race_round(
    response: Response,
    race_round: RaceRoundSetSchema,
    token: str = Depends(authorized_only),
    db: AsyncSession = Depends(get_db),
):
    service = RaceRoundService(db)
    return await service.set_race_rounds(response, token, race_round)


@race_rounds.post(URLs.set_race_rounds_in_bulk.value)
async def set_race_rounds_in_bulk(
    response: Response,
    races_rounds: list[RaceRoundSetSchema],
    token: str = Depends(authorized_only),
    db: AsyncSession = Depends(get_db),
):
    service = RaceRoundService(db)
    return await service.set_race_rounds_in_bulk(response, token, races_rounds)
