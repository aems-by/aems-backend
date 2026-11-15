from pydantic import BaseModel


class EquipmentGetSchema(BaseModel):
    id: int
    equipment: str

    class Config:
        from_attributes = True
