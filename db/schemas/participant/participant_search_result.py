from pydantic import BaseModel

class ParticipantSearchResultSchema(BaseModel):
    id: int
    first_name: str
    second_name: str
    third_name: str | None
    birth_date: str
    # создатель записи: фронт помечает чужих участников
    creator_id: int | None = None

    class Config:
        from_attributes = True