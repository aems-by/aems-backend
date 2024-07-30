from pydantic import field_validator, Field, EmailStr

from db.schemas.race_round.race_round import RaceRoundSchema


class RaceRoundSetSchema(RaceRoundSchema):
    race_round_id: int
    result: float

    @field_validator("result")
    def validate(cls, value):
        if value < 0:
            raise ValueError("Value must positive")
        return value
