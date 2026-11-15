from pydantic import BaseModel

from db.schemas.event.event_get import EventGetSchema
from db.schemas.nomination.nomination_get import NominationGetSchema
from db.schemas.organizer.organizer_get import OrganizerGetSchema


class EventWithNominationsSchema(BaseModel):
    event: EventGetSchema
    nominations: list[NominationGetSchema]
    organizers: list[OrganizerGetSchema]

    class Config:
        from_attributes = True
