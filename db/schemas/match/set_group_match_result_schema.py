from pydantic import BaseModel

from db.schemas.nomination_event.nomination_event import NominationEventSchema


class SetGroupMatchResultSchema(BaseModel):
    nomination_event: NominationEventSchema

    match_id: int
    team1_score: int
    team2_score: int
