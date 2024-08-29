from pydantic import BaseModel
from pydantic_core import Url


class NominationEventByIdGetSchema(BaseModel):
    reglament: Url

    registration_finished: bool
    tournament_started: bool
    tournament_finished: bool
