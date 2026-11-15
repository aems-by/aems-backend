from pydantic import BaseModel


class CriteriaTeamGetSchema(BaseModel):
    criteria_id: int
    criteria_name: str
    max_score: int
    score: int | None
