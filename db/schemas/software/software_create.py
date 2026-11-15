from pydantic import BaseModel


class SoftwareCreateSchema(BaseModel):
    name: str
