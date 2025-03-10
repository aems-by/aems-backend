from typing import cast

from sqlalchemy import ColumnElement, select
from sqlalchemy.ext.asyncio import AsyncSession

from db.models.equipment import Equipment
from db.schemas.equipment.equipment_update import EquipmentUpdateSchema


async def get_equipment_by_id_db(db: AsyncSession, equipment_id: int):
    equipment_db = await (
        db.execute(select(Equipment)
        .filter(cast("ColumnElement[bool]", Equipment.id == equipment_id))
        )
    )
    return equipment_db.scalars().first()


async def update_equipment_db(
    db: AsyncSession, equipment_db: type(Equipment), equipment_data: EquipmentUpdateSchema
):
    equipment_db.equipment = equipment_data.name
    db.add(equipment_db)
    await db.commit()
