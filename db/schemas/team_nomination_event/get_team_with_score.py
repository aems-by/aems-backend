from db.schemas.team.team_get import TeamGetSchema
from pydantic import BaseModel


class GetTeamWithScoreSchema(BaseModel):
    team: TeamGetSchema
    score: int
    standing: int | None