from pydantic import BaseModel

from db.schemas.nomination_event.append_nomination_event import (
    AppendNominationEventSchema,
)


class AppendNominationEventOlympicSchema(BaseModel):
    append_nomination_event_data: AppendNominationEventSchema
    group_count: int
    play_of_participants_count: int
