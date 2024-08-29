from pydantic import BaseModel, Field


class NominationCreateSchema(BaseModel):
    name: str = Field()

    class Config:
        from_attributes = True
