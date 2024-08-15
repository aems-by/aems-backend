from pydantic import BaseModel


class AppendNominationEventSchema(BaseModel):
    event_id: int
    nomination_name: str
    reglament: str = "https://noreglament.by"
    judges_ids: list[int]
