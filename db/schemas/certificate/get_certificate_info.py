from datetime import date
from pydantic import BaseModel


class GetCertificateInfoSchema(BaseModel):
    id: int

    event_name: str
    nomination_name: str
    event_start_date: date
    event_end_date: date | None
    
    participant_name: str
    participant_id: int
    participant_educational_institution: str

    organizers: list[str]
