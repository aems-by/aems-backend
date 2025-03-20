from typing import cast

from sqlalchemy.orm import Session
from sqlalchemy import ColumnElement

from db.models.software import Software
from db.schemas.software.software_update import SoftwareUpdateSchema


def get_software_by_id_db(db: Session, software_id: int):
    software_db = (
        db.query(Software)
        .filter(cast("ColumnElement[bool]", Software.id == software_id))
        .first()
    )
    return software_db


def update_software_db(
    db: Session, software_db: type(Software), software_data: SoftwareUpdateSchema
):
    software_db.software = software_data.name
    db.add(software_db)
    db.commit()
