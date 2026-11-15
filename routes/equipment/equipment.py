from fastapi import Depends, APIRouter
from sqlalchemy.orm import Session

from db.schemas.equipment.equipment_update import EquipmentUpdateSchema
from dependencies.dependencies import get_db
from routes.equipment.equipment_service import EquipmentService
from urls import URLs

equipment = APIRouter(
    prefix=URLs.equipment_prefix.value, tags=URLs.equipment_tags.value
)


@equipment.patch(URLs.equipment_update.value)
async def update_equipment(
    equipment_data: EquipmentUpdateSchema,
    db: Session = Depends(get_db),
):
    service = EquipmentService(db)
    return service.update(equipment_data)
