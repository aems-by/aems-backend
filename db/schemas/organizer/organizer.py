from pydantic import BaseModel, Field


class OrganizerSchema(BaseModel):
    id: int
    name: str = Field()

    class Config:
        from_attributes = True
