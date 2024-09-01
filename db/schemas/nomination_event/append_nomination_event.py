from pydantic import BaseModel
from pydantic_core import Url


class AppendNominationEventSchema(BaseModel):
    event_id: int
    nomination_name: str
    reglament: Url = "https://noreglament.by"
    judges_ids: list[int]
