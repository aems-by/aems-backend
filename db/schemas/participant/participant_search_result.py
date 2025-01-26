from pydantic import BaseModel

class ParticipantSearchResultSchema(BaseModel):
    id: int
    first_name: str
    second_name: str
    third_name: str | None
    birth_date: str

    class Config:
        from_attributes = True