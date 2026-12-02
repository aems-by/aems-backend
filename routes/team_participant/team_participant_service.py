from pydantic import EmailStr
from sqlalchemy.orm import Session
from starlette.responses import Response

from db.models.participant import Participant
from db.models.team import Team
from db.models.user import User
from db.schemas.team.team import TeamSchema
from db.schemas.team_participant.team_participant_append import (
    TeamParticipantAppendSchema,
)
from db.schemas.token.token_decoded import TokenDecodedSchema
from db.schemas.user.user_role import UserRole
from managers.event import EventManager
from managers.nomination import NominationManager
from managers.nomination_event import NominationEventManager
from managers.participant import ParticipantManager
from managers.team import TeamManager
from managers.team_participant import TeamParticipantManager
from managers.token import TokenManager
from managers.user import UserManager
from utils.ip_access import has_foreign_access
from utils.validation_util import Validator


class TeamParticipantService:
    __db: Session

    def __init__(self, db):
        self.__db = db

        self.__token_manager = TokenManager(db)
        self.__participant_manager = ParticipantManager(db)
        self.__team_manager = TeamManager(db)
        self.__team_participant_manager = TeamParticipantManager(db)
        self.__user_manager = UserManager(db)
        self.__nomination_event_manager = NominationEventManager(db)
        self.__event_manager = EventManager(db)
        self.__nomination_manager = NominationManager(db)
        self.__validator = Validator(db)

        self.__participant_appended_to_team_message = "participant appended to team"
        self.__participant_deleted_team = "participant deleted from team"


    def append_participant_to_team(
        self, response: Response, token: str, participants_ids: int, team_id: int
    ) -> dict[str, str]:
        decoded_token = self.__token_manager.decode_token(token, response)
        user_db = self.__user_manager.get_user_by_id_or_raise_if_not_found(
            decoded_token.user_id
        )

        team_db = self.__team_manager.get_by_id_or_raise_if_not_found(team_id)
        self.__team_manager.raise_exception_if_team_default(team_db.name)

        participants_dbs = set()
        for participant_id in participants_ids:
            try:
                participant = self.__get_and_check_participant(participant_id, team_db, user_db)
            except:
                continue
            
            if participant is not None:
                participants_dbs.add(participant)

        if participants_dbs:
            self.__team_participant_manager.append_participants_to_team(
                participants_dbs, team_db
            )

        return {"message": self.__participant_appended_to_team_message}
    
    def check_ownership_for_not_admin(
        self,
        participant_db: type(Participant),
        team_db: type(Team),
        user_db: type(User),
    ):
        is_owner = (
            team_db.creator_id == user_db.id
            and participant_db.creator_id == user_db.id
        )
        if is_owner:
            return
        # чужие команды и участники — только администратору
        # с адреса полного доступа (201.58.181.127)
        if user_db.role == UserRole.admin and has_foreign_access(
            None, user_db.role
        ):
            return
        self.__team_manager.raise_exception_if_owner_wrong(team_db, user_db.id)
        self.__participant_manager.raise_exception_if_owner_wrong(
            participant_db, user_db
        )

    def get_participants_by_relation_to_nomination_event_team(
        self,
        response: Response,
        token: str,
        event_id: int,
        nomination_id: int,
        team_id: int,
        related: bool,
    ):
        decoded_token = self.__token_manager.decode_token(token, response)
        user_db = self.__user_manager.get_user_by_id_or_raise_if_not_found(
            decoded_token.user_id
        )

        event_db = self.__event_manager.get_by_id_or_raise_if_not_found(event_id)
        nomination_db = (
            self.__nomination_manager.get_by_id_or_raise_exception_if_not_found(
                nomination_id
            )
        )
        nomination_event_db = self.__nomination_event_manager.get_by_event_nomination(
            event_db, nomination_db
        )
        self.__nomination_event_manager.raise_exception_if_not_found(
            nomination_event_db
        )
        team_db = self.__team_manager.get_by_id_or_raise_if_not_found(team_id)
        self.__nomination_event_manager.raise_exception_if_user_not_in_judge_command(
            nomination_event_db,
            user_db,
            has_foreign_access(None, user_db.role),
        )
        return self.__team_participant_manager.get_participants_by_relation_to_nomination_event_team(
            nomination_event_db, team_db, related
        )

    def delete_team_participant(
        self,
        response: Response,
        token: str,
        team_id: int,
        participants_ids: list[int]
    ):
        decoded_token = self.__token_manager.decode_token(token, response)
        self.__user_manager.get_user_by_id_or_raise_if_not_found(decoded_token.user_id)

        team_db = self.__team_manager.get_by_id_or_raise_if_not_found(team_id)
        user_db = self.__user_manager.get_user_by_id_or_raise_if_not_found(
            decoded_token.user_id
        )
        # чужую команду участники покидают только с адреса полного доступа
        if not (
            team_db.creator_id == decoded_token.user_id
            or (
                user_db.role == UserRole.admin
                and has_foreign_access(None, user_db.role)
            )
        ):
            self.__team_manager.raise_exception_if_owner_wrong(
                team_db, decoded_token.user_id
            )

        participants_db = []
        for id in participants_ids:
            participants_db.append(self.__participant_manager.get_by_id_or_raise_if_not_found(id))

        self.__team_participant_manager.delete_team_participants(participants_db, team_db)
        return {"message": self.__participant_deleted_team}

    def __get_and_check_participant(self, participant_id: int, team_db: type(Team), user_db: type(User)):      
        participant_db = self.__participant_manager.get_by_id_or_raise_if_not_found(
            participant_id
        )

        self.check_ownership_for_not_admin(
            participant_db, team_db, user_db
        )
        self.__team_participant_manager.raise_exception_if_participant_already_in_team(
            participant_db, team_db
        )
        self.__team_manager.raise_exception_if_team_default(team_db.name)

        return participant_db
