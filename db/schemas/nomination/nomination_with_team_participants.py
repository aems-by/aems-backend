from pydantic import BaseModel

from db.schemas.team_participant.team_participant import TeamParticipantsSchema


class NominationWithTeamParticipants(BaseModel):
    nomination_name: str
    is_in_judge_command: bool
    team_participants: list[TeamParticipantsSchema]
