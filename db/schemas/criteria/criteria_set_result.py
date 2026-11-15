from pydantic import BaseModel

from db.schemas.nomination_event.criteria_nomination_event import (
    CriteriaNominationEventSchema,
)


class CriteriaSetResultSchema(BaseModel):
    nomination_event: CriteriaNominationEventSchema
    criteria_id: int
    team_id: int
    score: int
