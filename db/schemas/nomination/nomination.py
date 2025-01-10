from pydantic import BaseModel, Field


class NominationSchema(BaseModel):
    id: int
    name: str = Field()

    class Config:
        from_attributes = True
