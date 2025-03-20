from sqlalchemy.orm import Session

from db.schemas.software.software_update import SoftwareUpdateSchema
from managers.software_manager import SoftwareManager


class SoftwareService:
    def __init__(self, db: Session):
        self.__db = db

        self.__software_manager = SoftwareManager(self.__db)

        self.__software_updated_message = "software updated"

    def update(self, software_data: SoftwareUpdateSchema):
        software_db = self.__software_manager.get_by_id_or_raise_exception_if_not_found(
            software_data.id
        )
        self.__software_manager.update(software_db, software_data)
        return {"message": self.__software_updated_message}
