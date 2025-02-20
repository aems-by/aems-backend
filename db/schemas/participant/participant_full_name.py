from pydantic import BaseModel

class GetParticipantFullName(BaseModel):
    first_name: str
    second_name: str
    third_name: str | None

    class Config:
        from_attributes = True