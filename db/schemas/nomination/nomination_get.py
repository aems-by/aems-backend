from pydantic import BaseModel, Field
from pydantic_core import Url

from db.schemas.nomination_event.nomination_event_type import NominationEventType


class NominationGetSchema(BaseModel):
    id: int
    name: str = Field(min_length=5)

    reglament: Url | None = None
    participant_count: int | None = None
    kind: str | None = None

    class Config:
        from_attributes = True
