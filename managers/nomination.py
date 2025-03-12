from fastapi import HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from starlette import status

from db.crud.nomination.nomination import (
    get_nominations_db,
    update_nomination_db,
    create_nomination_db,
    get_event_related_nominations,
    get_event_related_nominations_starts_with,
    get_event_not_related_nominations_starts_with,
    get_event_not_related_nominations,
    get_nomination_by_name_and_user_id_db,
    get_nomination_by_id_and_user_id_db,
    get_nomination_by_id,
)
from db.models.nomination import Nomination
from db.schemas.nomination.nomination_create import NominationCreateSchema
from db.schemas.nomination.nomination_get import NominationGetSchema
from db.schemas.nomination.nomination_update import NominationUpdateSchema


class NominationManager:
    __db: AsyncSession

    def __init__(self, db: AsyncSession):
        self.__db = db

        self.__nomination_does_not_exist_error = "nomination not found"
        self.__nomination_name_taken_error = "nomination name taken"

    async def create(self, user_id: int, nomination: NominationCreateSchema):
        nomination_db = await create_nomination_db(self.__db, user_id, nomination)
        return nomination_db

    async def list(self, user_id: int, offset: int, limit: int) -> list[NominationGetSchema]:
        nominations_db = await get_nominations_db(self.__db, user_id, offset, limit)
        nominations = [
            NominationGetSchema.from_orm(nomination_db)
            for nomination_db in nominations_db
        ]
        return nominations

    async def get_by_name_and_user_id_or_raise_exception_if_not_found(
        self, user_id: int, name: str
    ) -> type(Nomination):
        nomination_db = await get_nomination_by_name_and_user_id_db(self.__db, user_id, name)
        self.raise_exception_if_not_found(nomination_db)
        return nomination_db

    async def update(
        self, nomination_db: type(Nomination), new_nomination: NominationUpdateSchema
    ):
        await update_nomination_db(self.__db, nomination_db, new_nomination)

    async def get_event_related_nominations(self, event_db, offset, limit):
        nominations_db = await get_event_related_nominations(
            self.__db, event_db, offset, limit
        )
        return nominations_db

    async def get_event_not_related_nominations(self, event_db, offset, limit):
        nominations_db = await get_event_not_related_nominations(
            self.__db, event_db, offset, limit
        )
        return nominations_db

    async def get_event_related_nominations_starts_with(self, event_db, title, offset, limit):
        nominations_db = await get_event_related_nominations_starts_with(
            self.__db, event_db, title, offset, limit
        )
        return nominations_db

    async def get_event_not_related_nominations_starts_with(
        self, event_db, title, offset, limit
    ):
        nominations_db = await get_event_not_related_nominations_starts_with(
            self.__db, event_db, title, offset, limit
        )
        return nominations_db

    def get_by_id_and_user_id(
        self, user_id: int, nomination_id: int
    ) -> Nomination | None:
        nomination_db = get_nomination_by_id_and_user_id_db(
            self.__db, user_id, nomination_id
        )
        return nomination_db

    async def get_by_id(self, nomination_id: int) -> Nomination | None:
        nomination_db = await get_nomination_by_id(self.__db, nomination_id)
        return nomination_db

    async def get_by_id_or_raise_exception_if_not_found(self, nomination_id: int):
        nomination_db = await self.get_by_id(nomination_id)
        return nomination_db if nomination_db else self.raise_exception_if_not_found(nomination_db)

    def get_by_id_and_user_id_or_raise_exception_if_not_found(
        self, user_id: int, nomination_id: int
    ) -> Nomination:
        nomination_db = self.get_by_id_and_user_id(user_id, nomination_id)
        self.raise_exception_if_not_found(nomination_db)
        return nomination_db

    def raise_exception_if_name_taken(self, nomination_db: Nomination | None):
        if nomination_db:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail={"error": self.__nomination_name_taken_error},
            )

    def raise_exception_if_not_found(self, nomination_db: Nomination | None):
        if nomination_db is None:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail={"error": self.__nomination_does_not_exist_error},
            )
