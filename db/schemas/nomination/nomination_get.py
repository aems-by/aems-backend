from pydantic import BaseModel, Field

from db.schemas.nomination_event.nomination_event_type import NominationEventType


class NominationGetSchema(BaseModel):
    id: int
    name: str = Field(min_length=5)

    reglament: str | None = None
    participant_count: int | None = None
    type_: NominationEventType | None = None

    class Config:
        from_attributes = True
