from typing import cast

from sqlalchemy import ColumnElement
from sqlalchemy.orm import Session

from db.models.equipment import Equipment
from db.schemas.equipment.equipment_update import EquipmentUpdateSchema


def get_equipment_by_id_db(db: Session, equipment_id: int):
    equipment_db = (
        db.query(Equipment)
        .filter(cast("ColumnElement[bool]", Equipment.id == equipment_id))
        .first()
    )
    return equipment_db


def update_equipment_db(
    db: Session, equipment_db: type(Equipment), equipment_data: EquipmentUpdateSchema
):
    equipment_db.equipment = equipment_data.name
    db.add(equipment_db)
    db.commit()
