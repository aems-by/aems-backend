from pydantic import BaseModel


class EquipmentUpdateSchema(BaseModel):
    id: int
    name: str
