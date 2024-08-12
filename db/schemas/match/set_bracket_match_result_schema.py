from pydantic import BaseModel

from db.schemas.nomination_event.olympyc_nomination_event import (
    OlympicNominationEventSchema,
)


class SetBracketMatchResultSchema(BaseModel):
    nomination_event: OlympicNominationEventSchema

    match_id: int
    team1_score: int
    team2_score: int
