from pydantic import BaseModel


class SoftwareGetSchema(BaseModel):
    id: int
    software: str

    class Config:
        from_attributes = True
