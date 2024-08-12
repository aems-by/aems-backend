from pydantic import BaseModel

from db.schemas.nomination_event.olympic_nomination_event import (
    olympicNominationEventSchema,
)


class StartGroupTournamentSchema(BaseModel):
    olympic_nomination_event: olympicNominationEventSchema
