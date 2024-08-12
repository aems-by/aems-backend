from pydantic import BaseModel

from db.schemas.event.event_get import EventGetSchema
from db.schemas.nomination.nomination_get import NominationGetSchema


class EventWithNominationsSchema(BaseModel):
    event: EventGetSchema
    nominations: list[NominationGetSchema]

    class Config:
        from_attributes = True
