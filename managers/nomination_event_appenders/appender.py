from sqlalchemy.orm import Session
from starlette.responses import Response

from db.models.event import Event
from db.models.nomination_event import NominationEvent
from db.models.user import User
from db.schemas.nomination.nomination_create import NominationCreateSchema
from db.schemas.nomination_event.nomination_event_type import (
    AppendNominationEvent,
    NominationEventType,
)
from db.schemas.token.token_decoded import TokenDecodedSchema
from managers.event import EventManager
from managers.nomination import NominationManager
from managers.nomination_event import NominationEventManager
from managers.token import TokenManager
from managers.user import UserManager
from utils.ip_access import has_foreign_access


class NominationEventAppender:
    def __init__(
            self,
            db: Session,
            response: Response,
            token: str,
            nomination_event: AppendNominationEvent,
    ):
        self.__db = db

        self.__token_manager = TokenManager(db)
        self.__event_manager = EventManager(db)
        self.__nomination_manager = NominationManager(db)
        self.__nomination_event_manager = NominationEventManager(db)
        self.__user_manager = UserManager(db)

        self.init_validated_entities(response, token, nomination_event)

    def __validate_user(
            self,
            decoded_token: TokenDecodedSchema,
            event_db: type(Event),
            judges_db: list[type(User)],
            user_db: type(User),
            nomination_event: AppendNominationEvent
    ):
        self.__user_manager.raise_exception_if_user_specialist(decoded_token.role)
        self.__user_manager.raise_exception_if_judges_not_found(
            judges_db, nomination_event.append_nomination_event_data.judges_ids
        )
        # администратор с адреса полного доступа может добавлять
        # номинации и в чужое мероприятие
        self.__event_manager.raise_exception_if_user_not_judge_or_owner(
            event_db,
            user_db.id,
            has_foreign_access(None, decoded_token.role),
        )

    def init_validated_entities(
            self,
            response: Response,
            token: str,
            nomination_event: AppendNominationEvent,
    ):
        (
            decoded_token,
            event_db,
            nomination_db,
            user_db,
            judges_db,
        ) = self.__get_entities(response, token, nomination_event)

        self.decoded_token = decoded_token
        self.event_db = event_db
        self.nomination_db = nomination_db
        self.user_db = user_db

        if user_db.id != event_db.owner_id:
            owner_db = self.__user_manager.get_user_by_id_or_raise_if_not_found(
                event_db.owner_id
            )
            judges_db.append(owner_db)

        self.judges_db = judges_db

    def __get_entities(
            self,
            response: Response,
            token: str,
            nomination_event: AppendNominationEvent,
    ):
        decoded_token = self.__token_manager.decode_token(token, response)
        event_db = self.__event_manager.get_by_id_or_raise_if_not_found(
            nomination_event.append_nomination_event_data.event_id
        )

        user_db = self.__user_manager.get_user_by_id_or_raise_if_not_found(
            decoded_token.user_id
        )
        judges_db = self.__user_manager.get_judges_by_ids(
            nomination_event.append_nomination_event_data.judges_ids
        )

        self.__validate_user(
            decoded_token,
            event_db,
            judges_db,
            user_db,
            nomination_event,
        )

        nomination_db = self.__nomination_manager.create(
            decoded_token.user_id,
            NominationCreateSchema(
                name=nomination_event.append_nomination_event_data.nomination_name
            ),
        )

        return (
            decoded_token,
            event_db,
            nomination_db,
            user_db,
            judges_db,
        )
