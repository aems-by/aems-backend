from pydantic import BaseModel

from db.schemas.criteria.criteria_create import CriteriaCreateSchema
from db.schemas.nomination_event.append_nomination_event import (
    AppendNominationEventSchema,
)


class AppendNominationEventCriteriaSchema(BaseModel):
    append_nomination_event_data: AppendNominationEventSchema
    criterias: list[CriteriaCreateSchema]
