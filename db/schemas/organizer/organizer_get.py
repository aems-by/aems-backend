from pydantic import BaseModel, Field


class OrganizerGetSchema(BaseModel):
    id: int
    name: str = Field()

    class Config:
        from_attributes = True
