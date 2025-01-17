from pydantic import BaseModel


class CriteriaCreateSchema(BaseModel):
    name: str
    max_score: int
