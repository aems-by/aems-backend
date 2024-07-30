from typing import Annotated

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session
from starlette.responses import Response

from db.schemas.nomination_event.time_nomination_event import TimeNominationEventSchema
from db.schemas.race_round.race_round_create import RaceRoundSetSchema
from db.schemas.race_round.race_round_update import RaceRoundUpdateSchema
from dependencies.dependencies import get_db, authorized_only
from routes.race_round.race_round_service import RaceRoundService
from urls import URLs

race_rounds = APIRouter(prefix=URLs.race_round_prefix.value, tags=URLs.race_round_tags.value)


@race_rounds.get(URLs.race_round.value)
async def get_race_rounds(
        response: Response,
        nomination_event: TimeNominationEventSchema = Depends(),
        token: str = Depends(authorized_only),
        db: Session = Depends(get_db)
):
    service = RaceRoundService(db)
    return service.get_race_rounds(response, token, nomination_event)


@race_rounds.post(URLs.race_round.value)
async def set_race_round(
        response: Response,
        race_round: RaceRoundSetSchema,
        token: str = Depends(authorized_only),
        db: Session = Depends(get_db)
):
    service = RaceRoundService(db)
    return service.set_race_rounds(response, token, race_round)



