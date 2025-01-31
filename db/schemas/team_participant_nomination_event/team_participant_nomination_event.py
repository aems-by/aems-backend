from typing import List

from pydantic import BaseModel


class TeamParticipantNominationEventGetSchema(BaseModel):
    id: int
    team_participant_id: int
    nomination_event_id: int
    supervisor_first_name: str
    supervisor_second_name: str
    supervisor_third_name: str
    educational_institution: str
    additional_educational_institution: str | None
    softwares: List[str]
    equipments: List[str]

    class Config:
        from_attributes = True
