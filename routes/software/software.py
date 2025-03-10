from fastapi import Depends, APIRouter
from sqlalchemy.ext.asyncio import AsyncSession

from db.schemas.software.software_update import SoftwareUpdateSchema
from dependencies.dependencies import get_db
from routes.software.software_service import SoftwareService
from urls import URLs

software = APIRouter(prefix=URLs.software_prefix.value, tags=URLs.software_tags.value)


@software.patch(URLs.software_update.value)
async def update_software(
    software_data: SoftwareUpdateSchema,
    db: AsyncSession = Depends(get_db),
):
    service = SoftwareService(db)
    return await service.update(software_data)
