from pydantic import BaseModel


class SoftwareUpdateSchema(BaseModel):
    id: int
    name: str
