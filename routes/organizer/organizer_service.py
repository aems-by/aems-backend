from starlette.responses import Response

from db.crud.organizer.organizer import get_organizer_by_name_db
from db.schemas.organizer.organizer_create import OrganizerCreateSchema
from db.schemas.organizer.organizer_get import OrganizerGetSchema
from db.schemas.organizer.organizer_update import OrganizerUpdateSchema
from managers.event import EventManager
from managers.organizer import OrganizerManager
from managers.token import TokenManager
from managers.user import UserManager


class OrganizersService:

    def __init__(self, db):
        self.__db = db

        self.__organizer_manager = OrganizerManager(db)
        self.__token_manager = TokenManager(db)
        self.__user_manager = UserManager(db)
        self.__event_manager = EventManager(db)

        self.__organizers_created_message = "organizers created"
        self.__organizer_created_message = "organizer created"
        self.__organizer_updated_message = "organizer updated"

    async def list(
        self, response: Response, token: str, offset: int, limit: int
    ) -> list[OrganizerGetSchema]:
        await self.__token_manager.decode_token(token, response)
        organizers = await self.__organizer_manager.list(
            offset, limit
        )
        return organizers

    async def create(
        self, response: Response, token: str, organizer_data: OrganizerCreateSchema
    ) -> dict[str, str]:
        await self.__token_manager.decode_token(token, response)
        organizer_db = await get_organizer_by_name_db(
            self.__db, organizer_data.name
        )
        self.__organizer_manager.raise_exception_if_name_taken(organizer_db)
        await self.__organizer_manager.create(organizer_data)
        return {"message": self.__organizer_created_message}

    async def update(
        self, response: Response, token: str, organizer_data: OrganizerUpdateSchema
    ):
        await self.__token_manager.decode_token(token, response)
        organizer_db = await (
            self.__organizer_manager.get_by_id_or_raise_exception_if_not_found(
                organizer_data.id
            )
        )
        self.__organizer_manager.raise_exception_if_not_found(organizer_db)

        new_organizer_db = await get_organizer_by_name_db(
            self.__db, organizer_data.new_name
        )
        self.__organizer_manager.raise_exception_if_name_taken(new_organizer_db)

        await self.__organizer_manager.update(organizer_db, organizer_data)
        return {"message": self.__organizer_updated_message}

    async def get_organizers_related_to_event(
        self, event_id: int
    ) -> list:
        event_db = await self.__event_manager.get_by_id(event_id)
        self.__event_manager.raise_exception_if_event_not_found(event_db)
        return [
            OrganizerGetSchema.from_orm(organizer_db)
            for organizer_db in await self.__organizer_manager.get_event_related_organizers(
                event_db
            )
        ]

    async def get_organizers_not_related_to_event(
        self, event_id: int, offset: int, limit: int
    ):
        event_db = await self.__event_manager.get_by_id(event_id)
        self.__event_manager.raise_exception_if_event_not_found(event_db)
        return [
            OrganizerGetSchema.from_orm(organizer_db)
            for organizer_db in await self.__organizer_manager.get_event_not_related_organizers(
                event_db, offset, limit
            )
        ]

    async def get_organizers_related_to_event_starts_with(
        self, event_id: int, title: str
    ):
        event_db = await self.__event_manager.get_by_id(event_id)
        self.__event_manager.raise_exception_if_event_not_found(event_db)
        return [
            OrganizerGetSchema.from_orm(organizer_db)
            for organizer_db in await self.__organizer_manager.get_event_related_organizers_starts_with(
                event_db, title
            )
        ]

    async def get_organizers_not_related_to_event_starts_with(
        self, event_id: int, title: str, offset: int, limit: int
    ):
        event_db = await self.__event_manager.get_by_id(event_id)
        self.__event_manager.raise_exception_if_event_not_found(event_db)
        return [
            OrganizerGetSchema.from_orm(organizer_db)
            for organizer_db in await self.__organizer_manager.get_event_not_related_organizers_starts_with(
                event_db, title, offset, limit
            )
        ]

    async def get_organizers_in_system_starts_with(
        self, title: str, offset: int, limit: int
    ):
        return [
            OrganizerGetSchema.from_orm(organizer_db)
            for organizer_db in await self.__organizer_manager.get_organizers_starts_with(
                title, offset, limit
            )
        ]
