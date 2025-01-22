from pydantic import BaseModel, field_validator, ConfigDict


class CriteriaCreateSchema(BaseModel):
    id: int | None = None
    name: str
    max_score: int

    model_config = ConfigDict(from_attributes=True)

    @field_validator("max_score")
    def validate(cls, value):
        if not isinstance(value, int) or value <= 0:
            raise ValueError("max score should be > 0")
            
        return value
