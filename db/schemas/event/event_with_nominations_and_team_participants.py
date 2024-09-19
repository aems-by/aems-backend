from pydantic import BaseModel

from db.schemas.nomination.nomination_with_team_participants import (
    NominationWithTeamParticipants,
)


class EventWithNominationsAndTeamParticipants(BaseModel):
    event_name: str
    nominations: list[NominationWithTeamParticipants]
