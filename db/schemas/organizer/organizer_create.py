from pydantic import BaseModel, Field


class OrganizerCreateSchema(BaseModel):
    name: str = Field()

    class Config:
        from_attributes = True
