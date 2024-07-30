from pydantic import field_validator, Field, BaseModel


class RaceRoundResultSchema(BaseModel):
    id: int
    result: float | None

    @field_validator("result")
    def validate(cls, value):
        if value is not None and value < 0:
            raise ValueError("Value must positive")
        return value

    class Config:
        from_attributes = True
