from pydantic import BaseModel

from db.schemas.match.bracket_match_schema import BracketMatchSchema


class BracketMatchesSchema(BaseModel):

    matches: list[BracketMatchSchema]
    third_place_match: int | None

    class Config:
        from_attributes = True
