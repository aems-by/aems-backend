from fastapi import HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from starlette import status

from db.crud.equipment.equipment import get_equipment_by_id_db, update_equipment_db
from db.models.equipment import Equipment
from db.schemas.equipment.equipment_update import EquipmentUpdateSchema


class EquipmentManager:
    def __init__(self, db: AsyncSession):
        self.__db = db

        self.__equipment_not_found_error = "equipment not found"

    async def get_by_id_or_raise_exception_if_not_found(self, equipment_id: int):
        equipment_db = await get_equipment_by_id_db(self.__db, equipment_id)
        self.raise_exception_if_not_found(equipment_db)
        return equipment_db

    async def update(
        self, equipment_db: type(Equipment), equipment_data: EquipmentUpdateSchema
    ):
        await update_equipment_db(self.__db, equipment_db, equipment_data)

    def raise_exception_if_not_found(self, equipment_db: type(Equipment) | None):
        if equipment_db is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail={"error": self.__equipment_not_found_error},
            )
