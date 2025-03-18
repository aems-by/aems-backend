from typing import List

from fastapi import HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from starlette import status

from db.crud.organizer.organizer import (
    get_organizers_db,
    update_organizer_db,
    create_organizer_db,
    get_event_related_organizers,
    get_event_related_organizers_starts_with,
    get_event_not_related_organizers_starts_with,
    get_event_not_related_organizers,
    get_organizer_by_id,
    get_organizer_by_name_db,
    get_organizers_starts_with,
    link_organizer_to_event_db,
    check_existing_entry,
)
from db.models.organizer import Organizer
from db.schemas.organizer.organizer_create import OrganizerCreateSchema
from db.schemas.organizer.organizer_get import OrganizerGetSchema
from db.schemas.organizer.organizer_update import OrganizerUpdateSchema


class OrganizerManager:
    __db: AsyncSession

    def __init__(self, db: AsyncSession):
        self.__db = db

        self.__organizer_does_not_exist_error = "organizer not found"
        self.__organizer_name_taken_error = "organizer name taken"

    async def create(self, organizer: OrganizerCreateSchema):
        organizer_db = await create_organizer_db(self.__db, organizer)
        return organizer_db

    async def list(self, offset: int, limit: int) -> list[OrganizerGetSchema]:
        organizers_db = await get_organizers_db(self.__db, offset, limit)
        organizers = [
            OrganizerGetSchema.from_orm(organizer_db)
            for organizer_db in organizers_db
        ]
        return organizers

    async def update(
            self, organizer_db: type(Organizer), new_organizer: OrganizerUpdateSchema
    ):
        await update_organizer_db(self.__db, organizer_db, new_organizer)

    async def get_event_related_organizers(self, event_db):
        organizers_db = await get_event_related_organizers(
            self.__db, event_db
        )
        return organizers_db

    async def get_event_not_related_organizers(self, event_db, offset, limit):
        organizers_db = await get_event_not_related_organizers(
            self.__db, event_db, offset, limit
        )
        return organizers_db

    async def get_event_related_organizers_starts_with(self, event_db, title):
        organizers_db = await get_event_related_organizers_starts_with(
            self.__db, event_db, title
        )
        return organizers_db

    async def get_event_not_related_organizers_starts_with(
            self, event_db, title, offset, limit
    ):
        organizers_db = await get_event_not_related_organizers_starts_with(
            self.__db, event_db, title, offset, limit
        )
        return organizers_db

    async def get_organizers_starts_with(
            self, title, offset, limit
    ):
        organizers_db = await get_organizers_starts_with(
            self.__db, title, offset, limit
        )
        return organizers_db

    async def get_by_id(self, organizer_id: int) -> Organizer | None:
        organizer_db = await get_organizer_by_id(self.__db, organizer_id)
        return organizer_db

    async def get_by_id_or_raise_exception_if_not_found(self, organizer_id: int):
        organizer_db = await self.get_by_id(organizer_id)
        self.raise_exception_if_not_found(organizer_db)
        return organizer_db

    async def process_organizers(self, organizers: List[str], event_id: int):
        for org_name in organizers:
            organizer_db = await get_organizer_by_name_db(self.__db, org_name)
            if not organizer_db:
                organizer_schema = OrganizerCreateSchema(name=org_name)
                organizer_db = await create_organizer_db(self.__db, organizer_schema)

            await self.__db.refresh(organizer_db)

            if not await check_existing_entry(self.__db, event_id, organizer_db.id):
                await link_organizer_to_event_db(self.__db, event_id, organizer_db.id)

    def raise_exception_if_name_taken(self, organizer_db: Organizer | None):
        if organizer_db:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail={"error": self.__organizer_name_taken_error},
            )

    def raise_exception_if_not_found(self, organizer_db: Organizer | None):
        if organizer_db is None:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail={"error": self.__organizer_does_not_exist_error},
            )
