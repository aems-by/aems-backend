from db.schemas.participant.participant_full_name import GetParticipantFullName
from db.schemas.team.team_get import TeamGetSchema
from pydantic import BaseModel

class TeamWithNominationEventParticipants(BaseModel):
    team: TeamGetSchema
    participants: list[GetParticipantFullName]