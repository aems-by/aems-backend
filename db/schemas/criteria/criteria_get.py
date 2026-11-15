from pydantic import BaseModel


class CriteriaGetSchema(BaseModel):
    id: int
    name: str
    max_score: int

    class Config:
        from_attributes = True
