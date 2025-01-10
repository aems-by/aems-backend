from pydantic import BaseModel, EmailStr

from db.schemas.nomination_event.nomination_event_type import NominationEventType


class NominationEventJudgeDataSchema(BaseModel):
    event_id: int
    nomination_id: int
    nomination_event_type: NominationEventType | None = NominationEventType.olympic

    judge_id: int
