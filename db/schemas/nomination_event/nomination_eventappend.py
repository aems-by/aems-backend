from pydantic import BaseModel

from db.schemas.criteria.criteria_create import CriteriaCreateSchema
from db.schemas.nomination_event.nomination_event_type import NominationEventType


class NominationEventAppendSchema(BaseModel):
    event_id: int
    nomination_name: str
    judges_ids: list[int]

    type: NominationEventType
    race_round_amount: int | None = None
    criterias: list[CriteriaCreateSchema] | None = None
