from pydantic import BaseModel, validator, field_validator

from db.schemas.nomination_event.olympyc_nomination_event import (
    OlympicNominationEventSchema,
)


class SetGroupMatchResultSchema(BaseModel):
    nomination_event: OlympicNominationEventSchema

    match_id: int
    team1_score: int
    team2_score: int
