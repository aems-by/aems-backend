from pydantic import BaseModel

from db.schemas.nomination_event.swiss_nomination_event import SwissNominationEventSchema


class SetSwissMatchResultSchema(BaseModel):
    nomination_event: SwissNominationEventSchema

    match_id: int
    team1_score: int
    team2_score: int
