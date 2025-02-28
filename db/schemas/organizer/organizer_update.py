from pydantic import BaseModel, Field


class OrganizerUpdateSchema(BaseModel):
    id: int
    new_name: str = Field()

    class Config:
        from_attributes = True
