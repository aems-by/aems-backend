from fastapi import HTTPException
from sqlalchemy.orm import Session
from starlette import status

from db.crud.software.software import get_software_by_id_db, update_software_db
from db.models.software import Software
from db.schemas.software.software_update import SoftwareUpdateSchema


class SoftwareManager:
    def __init__(self, db: Session):
        self.__db = db

        self.__software_not_found_error = "software not found"

    def get_by_id_or_raise_exception_if_not_found(self, software_id: int):
        software_db = get_software_by_id_db(self.__db, software_id)
        self.raise_exception_if_not_found(software_db)
        return software_db

    def update(self, software_db: type(Software), software_data: SoftwareUpdateSchema):
        update_software_db(self.__db, software_db, software_data)

    def raise_exception_if_not_found(self, software_db: type(Software) | None):
        if software_db is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail={"error": self.__software_not_found_error},
            )
