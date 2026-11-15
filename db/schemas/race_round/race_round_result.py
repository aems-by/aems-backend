from pydantic import BaseModel


class RaceRoundResultSchema(BaseModel):
    id: int
    result: str | None

    class Config:
        from_attributes = True
