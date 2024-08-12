from pydantic import BaseModel

from db.schemas.nomination_event.olympic_nomination_event import (
    olympicNominationEventSchema,
)


class SetBracketMatchResultSchema(BaseModel):
    nomination_event: olympicNominationEventSchema

    match_id: int
    team1_score: int
    team2_score: int
