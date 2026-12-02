from sqlalchemy.orm import Session
from starlette.responses import Response

from db.schemas.nomination_event.nomination_event import NominationEventSchema
from db.schemas.user.user_role import UserRole
from managers.event import EventManager
from managers.nomination import NominationManager
from managers.nomination_event import NominationEventManager
from managers.team import TeamManager
from managers.team_nomination_event import TeamNominationEventManager
from managers.token import TokenManager
from managers.user import UserManager
from utils.validation_util import Validator
from utils.ip_access import has_foreign_access


class TeamNominationEventService:
    __db: Session

    def __init__(self, db: Session):
        self.__db = db

        self.__token_manager = TokenManager(db)
        self.__validator = Validator(db)
        self.__nomination_manager = NominationManager(db)
        self.__event_manager = EventManager(db)
        self.__nomination_event_manager = NominationEventManager(db)

        self.__team_nomination_event_manager = TeamNominationEventManager(db)

        self.__team_manager = TeamManager(db)
        self.__user_manager = UserManager(db)

    def list_teams_nomination_event(
        self, response: Response, token: str, nomination_event: NominationEventSchema
    ) -> list:
        self.__token_manager.decode_token(token, response)

        nomination_db = (
            self.__nomination_manager.get_by_id_or_raise_exception_if_not_found(
                nomination_event.nomination_id
            )
        )
        self.__nomination_manager.raise_exception_if_not_found(nomination_db)

        event_db = self.__event_manager.get_by_id(nomination_event.event_id)
        self.__event_manager.raise_exception_if_event_not_found(event_db)

        nomination_event_db = (
            self.__nomination_event_manager.get_nomination_event_or_raise_if_not_found(
                nomination_db, event_db, nomination_event.type
            )
        )
        return self.__team_nomination_event_manager.list_teams_of_nomination_event(
            nomination_event_db
        )

    def delete_team_from_nomination_event(
            self,
            response: Response,
            token: str,
            team_id: int,
            nomination_event: NominationEventSchema,
    ):
        decoded_token = self.__token_manager.decode_token(token, response)

        team_db = self.__team_manager.get_by_id_or_raise_if_not_found(team_id)

        nomination_db = self.__nomination_manager.get_by_id_or_raise_exception_if_not_found(
                nomination_event.nomination_id
            )
        event_db = self.__event_manager.get_by_id(nomination_event.event_id)
        nomination_event_db = self.__nomination_event_manager.get_nomination_event_or_raise_if_not_found(
            nomination_db,
            event_db,
            nomination_event.type,
        )

        self.__team_nomination_event_manager.raise_exception_if_team_not_in_event_nomination(
            team_db, nomination_event_db
        )

        user_db = self.__user_manager.get_user_by_id_or_raise_if_not_found(
            decoded_token.user_id
        )
        self.__team_nomination_event_manager.raise_exception_if_user_not_owner_or_judge(
            user_db,
            team_db,
            nomination_event_db,
            event_db,
            has_foreign_access(None, decoded_token.role),
        )
        self.__nomination_event_manager.raise_exception_if_tournament_started(nomination_event_db)

        self.__team_nomination_event_manager.delete_team_from_nomination_event(
            nomination_event_db,
            team_db.participants
        )
