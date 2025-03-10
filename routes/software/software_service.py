from sqlalchemy.ext.asyncio import AsyncSession

from db.schemas.software.software_update import SoftwareUpdateSchema
from managers.software_manager import SoftwareManager


class SoftwareService:
    def __init__(self, db: AsyncSession):
        self.__db = db

        self.__software_manager = SoftwareManager(self.__db)

        self.__software_updated_message = "software updated"

    async def update(self, software_data: SoftwareUpdateSchema):
        software_db = await  self.__software_manager.get_by_id_or_raise_exception_if_not_found(
            software_data.id
        )
        await self.__software_manager.update(software_db, software_data)
        return {"message": self.__software_updated_message}
