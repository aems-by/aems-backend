from urllib.parse import urlparse

from pydantic import BaseModel, field_validator
from pydantic_core import Url


class NominationEventByIdGetSchema(BaseModel):
    reglament: str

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
