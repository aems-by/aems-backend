from typing import cast

from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import ColumnElement, select

from db.models.software import Software
from db.schemas.software.software_update import SoftwareUpdateSchema


async def get_software_by_id_db(db: AsyncSession, software_id: int):
    software_db = await (
        db.execute(select(Software)
        .filter(cast("ColumnElement[bool]", Software.id == software_id))
        )
    )
    return software_db.scalars().first()


async def update_software_db(
    db: AsyncSession, software_db: type(Software), software_data: SoftwareUpdateSchema
):
    software_db.software = software_data.name
    db.add(software_db)
    await db.commit()
