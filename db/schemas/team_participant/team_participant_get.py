from pydantic import BaseModel


class TeamParticipantSchema(BaseModel):
    team_id: int
    participant_id: int

    class Config:
        from_attributes = True
