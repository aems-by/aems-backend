from pydantic import BaseModel


class EquipmentCreateSchema(BaseModel):
    name: str
