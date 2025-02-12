from pydantic import BaseModel, Field


class TeamGetSchema(BaseModel):
    id: int
    name: str = Field(min_length=3)

    class Config:
        from_attributes = True
