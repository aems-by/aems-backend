from pydantic import BaseModel

from db.schemas.nomination_event.append_nomination_event_criteria import (
    AppendNominationEventCriteriaSchema,
)
from db.schemas.nomination_event.append_nomination_event_group import (
    AppendNominationEventGroupSchema,
)
from db.schemas.nomination_event.append_nomination_event_olympic import (
    AppendNominationEventOlympicSchema,
)
from db.schemas.nomination_event.append_nomination_event_time import (
    AppendNominationEventTimeSchema,
)


class AppendNominationEventSchema(BaseModel):
    event_id: int
    nomination_name: str
    judges_ids: list[int]


AppendNominationEvent = (
    AppendNominationEventTimeSchema
    | AppendNominationEventCriteriaSchema
    | AppendNominationEventGroupSchema
    | AppendNominationEventOlympicSchema
)
