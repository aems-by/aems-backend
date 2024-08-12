from pydantic import BaseModel, validator, field_validator

from db.schemas.nomination_event.olympic_nomination_event import (
    olympicNominationEventSchema,
)


class SetGroupMatchResultSchema(BaseModel):
    nomination_event: olympicNominationEventSchema

    match_id: int
    team1_score: int
    team2_score: int
