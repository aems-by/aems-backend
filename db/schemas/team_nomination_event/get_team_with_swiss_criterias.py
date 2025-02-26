from db.schemas.team_nomination_event.team_with_nomination_event_participants import TeamWithNominationEventParticipants
from pydantic import BaseModel


class GetTeamWithSwissCriteriaSchema(BaseModel):
    team: TeamWithNominationEventParticipants
    standing: int | None
    score: int
    point_diff: int | None
    tiebreak: int | None
    buchholz: int | None

