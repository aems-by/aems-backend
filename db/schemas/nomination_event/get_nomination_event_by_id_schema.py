from urllib.parse import urlparse

from pydantic import BaseModel, field_validator
from pydantic_core import Url

from db.schemas.user.user_get import UserGetSchema


class NominationEventByIdGetSchema(BaseModel):
    nomination_name: str
    reglament: str
    judges: list[UserGetSchema]

    registration_finished: bool
    tournament_started: bool
    tournament_finished: bool

    @field_validator("reglament")
    def validate_reglament(cls, value: str):

        try:
            result = urlparse(value)
            if all([result.scheme, result.netloc]) and result.scheme in [
                "http",
                "https",
            ]:
                return value
            raise ValueError
        except ValueError:
            raise ValueError(f"{value}, is not valid url")
