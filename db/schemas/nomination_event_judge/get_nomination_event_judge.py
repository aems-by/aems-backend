from typing import Annotated

from fastapi import Query
from pydantic import BaseModel

from db.schemas.nomination_event.nomination_event_type import NominationEventType


class GetNominationEventJudgeSchema(BaseModel):
    event_id: Annotated[int, Query()]
    nomination_id: Annotated[int, Query()]
    nomination_event_type: Annotated[
        NominationEventType | None, Query(default=NominationEventType.olympic)
    ]
