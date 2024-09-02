from urllib.parse import urlparse

from pydantic import BaseModel, field_validator
from pydantic_core import Url


class NominationEventByIdGetSchema(BaseModel):
    reglament: str

    registration_finished: bool
    tournament_started: bool
    tournament_finished: bool

    @field_validator("reglament")
    def validate_unique_phone_number(cls, value: str):

        try:
            result = urlparse(value)
            if all([result.scheme, result.netloc]):
                return value
            else:
                raise ValueError
        except ValueError:
            raise ValueError(f"{value}, is not valid url")
