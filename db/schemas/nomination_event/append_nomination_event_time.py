from pydantic import BaseModel

from db.schemas.nomination_event.append_nomination_event import (
    AppendNominationEventSchema,
)


class AppendNominationEventTimeSchema(BaseModel):
    append_nomination_event_data: AppendNominationEventSchema
    race_round_amount: int
