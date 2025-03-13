from sqlalchemy.ext.asyncio import AsyncSession

from db.schemas.equipment.equipment_update import EquipmentUpdateSchema
from managers.equipment_manager import EquipmentManager


class EquipmentService:
    def __init__(self, db: AsyncSession):
        self.__db = db

        self.__equipment_manager = EquipmentManager(self.__db)

        self.__equipment_updated_message = "equipment updated"

    async def update(self, equipment_data: EquipmentUpdateSchema):
        equipment_db = (
            await self.__equipment_manager.get_by_id_or_raise_exception_if_not_found(
                equipment_data.id
            )
        )
        await self.__equipment_manager.update(equipment_db, equipment_data)
        return {"message": self.__equipment_updated_message}
