from db.schemas.team_nomination_event.team_with_nomination_event_participants import TeamWithNominationEventParticipants
from pydantic import BaseModel


class GetTeamWithScoreAndPointsSchema(BaseModel):
    team: TeamWithNominationEventParticipants
    score: int
    points: int | None
    standing: int | None
