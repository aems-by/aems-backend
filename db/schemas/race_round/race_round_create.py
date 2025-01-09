import re

from pydantic import field_validator, Field, EmailStr

from db.schemas.race_round.race_round import RaceRoundSchema


class RaceRoundSetSchema(RaceRoundSchema):
    race_round_id: int
    result: str | None

    @field_validator("result")
    def validate(cls, value):
        pattern = r"^\d+:\d+\.\d+$"

        match = ""
        if isinstance(value, str):
            match = re.match(pattern, value)

        if not match and value:
            raise ValueError("Value error")
        return value
