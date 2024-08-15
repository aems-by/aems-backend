from fastapi import UploadFile, BackgroundTasks
from sqlalchemy.orm import Session
from starlette.responses import Response

from db.schemas.event.event_by_id import EventWithNominationsSchema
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
        self.__logo_updated_message = "logo updated"
        self.__rules_updated_message = "rules updated"

    def get_by_id(
        self, response: Response, token: str, event_id: int
    ) -> EventWithNominationsSchema:
        self.__token_manager.decode_token(token, response)
        data = self.__event_manager.get_event_with_nominations_by_id_or_raise_exception_if_not_found(
            event_id
        )
        return data

    def get_with_nominations(
        self, response: Response, token: str, offset: int, limit: int
    ) -> list[EventWithNominationsSchema]:
        self.__token_manager.decode_token(token, response)
        events_nominations = self.__event_manager.get_events_with_nominations(
            offset, limit
        )
        return events_nominations

    async def create(
        self,
        response: Response,
        token: str,
        background_tasks: BackgroundTasks,
        event_data: str,
        logo: UploadFile,
        rules: UploadFile,
    ) -> dict[str, str]:
        event = self.__event_manager.parse_data(event_data)
        decoded_token = self.__token_manager.decode_token(token, response)
        self.__user_manager.raise_exception_if_user_specialist(decoded_token.role)
        await self.__event_manager.create(
            event, logo, rules, background_tasks, decoded_token.user_id
        )
        return {"message": self.__event_created_message}

    def update(
        self,
        response: Response,
        token: str,
        event_data: str,
    ) -> dict[str, str]:
        event = self.__event_manager.parse_data(event_data)
        decoded_token = self.__token_manager.decode_token(token, response)
        self.__user_manager.raise_exception_if_user_specialist(decoded_token.role)
        self.__event_manager.update(event)
        return {"message": self.__event_updated_message}

    async def update_logo(
        self,
        response: Response,
        token: str,
        event_id: str,
        logo: UploadFile,
        background_tasks: BackgroundTasks,
    ):
        decoded_token = self.__token_manager.decode_token(token, response)
        event_id = self.__event_manager.parse_event_id(event_id)
        event_db = self.__event_manager.get_by_id_or_raise_if_not_found(event_id)
        self.__event_manager.raise_exception_if_owner_wrong(
            event_db, decoded_token.user_id
        )
        await self.__event_manager.update_logo(event_db, logo, background_tasks)
        return {"message": self.__logo_updated_message}

    async def update_rules(
        self,
        response: Response,
        token: str,
        event_id: str,
        rules: UploadFile,
        background_tasks: BackgroundTasks,
    ):
        decoded_token = self.__token_manager.decode_token(token, response)
        event_id = self.__event_manager.parse_event_id(event_id)
        event_db = self.__event_manager.get_by_id_or_raise_if_not_found(event_id)
        self.__event_manager.raise_exception_if_owner_wrong(
            event_db, decoded_token.user_id
        )
        await self.__event_manager.update_rules(event_db, rules, background_tasks)
        return {"message": self.__rules_updated_message}
