from fastapi import UploadFile
from sqlalchemy.orm import Session
from starlette.responses import Response

from db.schemas.event.event_by_id import EventWithNominationsSchema
from db.schemas.event.event_create import EventCreateSchema
from db.schemas.event.event_update import EventUpdateSchema
from managers.event import EventManager
from managers.token import TokenManager
from managers.user import UserManager


class EventsService:

    def __init__(self, db: Session):
        self.__db = db
        self.__token_manager = TokenManager(db)
        self.__user_manager = UserManager(db)
        self.__event_manager = EventManager(db)

        self.__event_created_message = "event created"
        self.__event_updated_message = "event updated"
        self.__event_deleted_message = "event deleted"

    def get_by_id(self, event_id: int) -> EventWithNominationsSchema:
        data = self.__event_manager.get_event_with_nominations_by_id_or_raise_exception_if_not_found(
            event_id
        )
        return data

    def get_with_nominations(
        self, offset: int, limit: int
    ) -> list[EventWithNominationsSchema]:
        events_nominations = self.__event_manager.get_events_with_nominations(
            offset, limit
        )
        return events_nominations

    async def create(
        self,
        response: Response,
        token: str,
        event: EventCreateSchema,
        logo: UploadFile,
        rules: UploadFile,
    ) -> dict[str, str]:
        decoded_token = self.__token_manager.decode_token(token, response)
        self.__user_manager.raise_exception_if_user_specialist(decoded_token.role)
        await self.__event_manager.create(event, logo, rules, decoded_token.user_id)
        return {"message": self.__event_created_message}

    def update(
        self,
        response: Response,
        token: str,
        event_data: EventUpdateSchema,
    ) -> dict[str, str]:
        decoded_token = self.__token_manager.decode_token(token, response)
        self.__user_manager.raise_exception_if_user_specialist(decoded_token.role)
        self.__event_manager.update(event_data)
        return {"message": self.__event_updated_message}
