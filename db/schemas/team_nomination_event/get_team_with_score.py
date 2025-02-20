from db.schemas.team_nomination_event.team_with_nomination_event_participants import TeamWithNominationEventParticipants
from pydantic import BaseModel


class GetTeamWithScoreSchema(BaseModel):
    team: TeamWithNominationEventParticipants
    score: int
    standing: int | None