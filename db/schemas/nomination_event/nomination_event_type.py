from enum import Enum

from db.schemas.nomination_event.append_nomination_event_criteria import (
    AppendNominationEventCriteriaSchema,
)
from db.schemas.nomination_event.append_nomination_event_group import (
    AppendNominationEventGroupSchema,
)
from db.schemas.nomination_event.append_nomination_event_olympic import (
    AppendNominationEventOlympicSchema,
)
from db.schemas.nomination_event.append_nomination_event_swiss import AppendNominationEventSwissSchema
from db.schemas.nomination_event.append_nomination_event_time import (
    AppendNominationEventTimeSchema,
)


class NominationEventType(str, Enum):
    time = "time"
    criteria = "criteria"
    group = "group"
    olympic = "olympic"
    swiss = "swiss"


AppendNominationEvent = (
    AppendNominationEventTimeSchema
    | AppendNominationEventCriteriaSchema
    | AppendNominationEventGroupSchema
    | AppendNominationEventOlympicSchema
    | AppendNominationEventSwissSchema
)
