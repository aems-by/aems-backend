from pydantic import BaseModel, EmailStr

from db.schemas.nomination_event.olympyc_nomination_event import (
    OlympicNominationEventSchema,
)
from db.schemas.team.team_get import TeamGetSchema


class SetBracketMatchResultSchema(BaseModel):
    nomination_event: OlympicNominationEventSchema

    match_id: int
    winner_team_name: str
