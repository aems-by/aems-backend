from fastapi import BackgroundTasks

from db.schemas.criteria.criteria_create import CriteriaCreateSchema
from managers.criteria_manager import CriteriaManager
from starlette.responses import Response

from db.models.nomination_event import NominationEvent
from db.schemas.nomination.nomination_create import NominationCreateSchema
from db.schemas.nomination_event.get_nomination_event_by_id_schema import (
    NominationEventByIdGetSchema,
)
from db.schemas.nomination_event.nomination_event import NominationEventSchema
from db.schemas.nomination_event.nomination_event_type import (
    NominationEventType,
    AppendNominationEvent,
)
from db.schemas.nomination_event.update_nomination_event_by_id_schema import (
    NominationEventByIdUpdateSchema,
)
from db.schemas.user.user_get import UserGetSchema
from db.schemas.user.user_role import UserRole
from managers.event import EventManager
from managers.nomination import NominationManager
from managers.nomination_event import NominationEventManager
from managers.nomination_event_appenders.appender import NominationEventAppender
from managers.nomination_event_appenders.criteria_appender import (
    CriteriaNominationEventAppender,
)
from managers.nomination_event_appenders.group_appender import (
    GroupNominationEventAppender,
)
from managers.nomination_event_appenders.olympic_appender import (
    OlympicNominationEventAppender,
)
from managers.nomination_event_appenders.swiss_appender import SwissNominationEventAppender
from managers.nomination_event_appenders.time_appender import (
    TimeNominationEventAppender,
)
from managers.nomination_event_judge import NominationEventJudgeManager
from managers.team_nomination_event import TeamNominationEventManager
from managers.token import TokenManager
from managers.user import UserManager
from utils.ip_access import has_foreign_access
from utils.retriever_util import Retriever
from utils.validation_util import Validator


class NominationEventService:
    def __init__(self, db):
        self.__db = db

        self.__team_nomination_event_manager = TeamNominationEventManager(db)
        self.__event_manager = EventManager(db)
        self.__validator = Validator(db)
        self.__token_manager = TokenManager(db)
        self.__nomination_event_manager = NominationEventManager(db)
        self.__criteria_manager = CriteriaManager(db)
        self.__user_manager = UserManager(db)
        self.__nomination_manager = NominationManager(db)
        self.__nomination_event_judge_manager = NominationEventJudgeManager(db)
        self.__retriever = Retriever(db)

        self.__nominations_appended_message = "nomination appended"
        self.__nomination_event_deleted_message = "nomination event deleted"
        self.__registration_closed_message = "registration closed"
        self.__registration_opened_message = "registration opened"
        self.__nomination_event_updated_message = "nomination event info updated"
        self.__event_hasnt_ended = "nomination event hasn't ended"

    def get_nominations_event_participant_count(
        self, response: Response, token: str, event_id: int
    ):
        self.__token_manager.decode_token(token, response)
        event_db = self.__event_manager.get_by_id_or_raise_if_not_found(event_id)
        return self.__nomination_event_manager.get_nominations_event_participant_count(
            event_db
        )

    def get_nominations_events_teams_participants(
        self, response: Response, token: str, offset: int, limit: int
    ) -> list:
        decoded_token = self.__token_manager.decode_token(token, response)
        if decoded_token.role != UserRole.judge:
            return self.__nomination_event_manager.get_all_nominations_events_teams_participants(
                offset, limit
            )
        return self.__nomination_event_manager.get_nominations_events_teams_participants_by_owner(
            offset, limit, decoded_token.user_id
        )

    def update_criteria_in_nomination(
        self, 
        response: Response, 
        token: str, 
        nomination_id: int, 
        event_id: int,
        criteria: list[CriteriaCreateSchema]
    ):
        decoded_token = self.__token_manager.decode_token(token, response)
        nomination_event_db = self.__get_nomination_event_or_raise_if_no_acces(
            event_id, nomination_id, decoded_token.user_id, decoded_token.role
        )

        self.__nomination_event_manager.update_criteria_in_nomination(
            nomination_event_db, criteria
        )

        return {"message": self.__nomination_event_updated_message}

    def edit_number_of_race_rounds(
        self,
        response: Response,
        token: str,
        nomination_id: int,
        event_id: int,
        rounds_num: int,
    ):
        decoded_token = self.__token_manager.decode_token(token, response)
        nomination_event_db = self.__get_nomination_event_or_raise_if_no_acces(
            event_id, nomination_id, decoded_token.user_id, decoded_token.role
        )

        self.__nomination_event_manager.edit_number_of_race_rounds(
            nomination_event_db, rounds_num
        )

        return {"message": self.__nomination_event_updated_message}

    def append_nomination_for_event(
        self,
        response: Response,
        token: str,
        nomination_event: AppendNominationEvent,
        type_: NominationEventType,
    ):
        self.__token_manager.decode_token(token, response)
        self.__event_manager.get_by_id_or_raise_if_not_found(
            nomination_event.append_nomination_event_data.event_id
        )

        appender = NominationEventAppender(
            self.__db, response, token, nomination_event
        )
        appenders = {
            NominationEventType.time: TimeNominationEventAppender(
                self.__db, appender
            ),
            NominationEventType.criteria: CriteriaNominationEventAppender(
                self.__db, appender
            ),
            NominationEventType.group: GroupNominationEventAppender(
                self.__db, appender
            ),
            NominationEventType.olympic: OlympicNominationEventAppender(
                self.__db, appender
            ),
            NominationEventType.swiss: SwissNominationEventAppender(
                self.__db, appender
            ),
        }
        appenders[type_].append(nomination_event)
        return {"message": self.__nominations_appended_message}

    def delete_nomination_from_event(
        self, response: Response, token: str, nomination_event: NominationEventSchema
    ):

        decoded_token, event_db, nomination_db, nomination_event_db = (
            self.__retriever.get_decoded_token_event_nomination_nomination_event(
                response, token, nomination_event
            )
        )
        self.__nomination_event_manager.raise_exception_if_nomination_owner_or_event_owner_wrong(
            event_db,
            nomination_db,
            decoded_token.user_id,
            has_foreign_access(None, decoded_token.role),
        )
        self.__nomination_event_manager.raise_exception_if_not_found(
            nomination_event_db
        )
        self.__nomination_event_manager.delete(nomination_event_db)
        return {"message": self.__nomination_event_deleted_message}

    def close_registration(
        self, response: Response, token: str, nomination_event: NominationEventSchema
    ):
        decoded_token, event_db, nomination_db, nomination_event_db = (
            self.__retriever.get_decoded_token_event_nomination_nomination_event(
                response, token, nomination_event
            )
        )
        self.__nomination_event_manager.raise_exception_if_not_found(
            nomination_event_db
        )
        self.__event_manager.raise_exception_if_owner_wrong(
            event_db,
            decoded_token.user_id,
            has_foreign_access(None, decoded_token.role),
        )
        self.__nomination_event_manager.close_registration(nomination_event_db)
        return {"message": self.__registration_closed_message}

    def open_registration(
        self, response: Response, token: str, nomination_event: NominationEventSchema
    ):
        decoded_token, event_db, nomination_db, nomination_event_db = (
            self.__retriever.get_decoded_token_event_nomination_nomination_event(
                response, token, nomination_event
            )
        )
        self.__event_manager.raise_exception_if_owner_wrong(
            event_db,
            decoded_token.user_id,
            has_foreign_access(None, decoded_token.role),
        )
        self.__nomination_event_manager.raise_exception_if_not_found(
            nomination_event_db
        )
        self.__nomination_event_manager.raise_exception_if_tournament_started(
            nomination_event_db
        )
        self.__nomination_event_manager.open_registration(nomination_event_db)
        return {"message": self.__registration_opened_message}

    def teams_participants_by_nomination_event_id(
        self,
        response: Response,
        token: str,
        related: bool,
        event_id: int,
        nomination_id: int,
        team_id: int = None,
        kind: NominationEventType = NominationEventType.olympic,
    ):
        nomination_event = NominationEventSchema(
            event_id=event_id, nomination_id=nomination_id, type=kind
        )
        decoded_token, event_db, nomination_db, nomination_event_db = (
            self.__retriever.get_decoded_token_event_nomination_nomination_event(
                response, token, nomination_event
            )
        )
        self.__nomination_event_manager.raise_exception_if_not_found(
            nomination_event_db
        )
        return (
            self.__nomination_event_manager.teams_participants_by_nomination_event_id(
                related, nomination_event_db, decoded_token.user_id, team_id
            )
        )

    def teams_participants_excel_by_nomination_event_id(
        self,
        background_tasks: BackgroundTasks,
        response: Response,
        token: str,
        event_id: int,
        nomination_id: int,
        kind: NominationEventType = NominationEventType.olympic,
    ):
        team_participants_data = self.teams_participants_by_nomination_event_id(
            response, token, True, event_id, nomination_id, kind=kind
        )

        event_db = self.__event_manager.get_by_id_or_raise_if_not_found(event_id)
        nomination_db = (
            self.__nomination_manager.get_by_id_or_raise_exception_if_not_found(nomination_id)
        )

        nomination_event_db = self.__get_nomination_event_db(event_id, nomination_id)
        self.__nomination_event_manager.raise_exception_if_not_found(nomination_event_db)

        judges = self.__nomination_event_judge_manager.list(nomination_event_db)

        return self.__nomination_event_manager.teams_participants_excel_by_nomination_event_id(
            background_tasks, nomination_db, event_db, team_participants_data, judges
        )

    def get_nomination_event_info(
        self, event_id: int, nomination_id: int
    ):
        nomination_event_db = self.__get_nomination_event_db(event_id, nomination_id)
        return self.__get_nomination_event_info_common(nomination_event_db)

    def update_nomination_event_info(
        self,
        response: Response,
        token: str,
        event_id: int,
        nomination_id: int,
        nomination_event_update_data: NominationEventByIdUpdateSchema,
    ):
        decoded_token = self.__token_manager.decode_token(token, response)
        event_db = self.__event_manager.get_by_id_or_raise_if_not_found(event_id)
        nomination_db = (
            self.__nomination_manager.get_by_id_or_raise_exception_if_not_found(
                nomination_id
            )
        )

        nomination_event_db = self.__nomination_event_manager.get_by_event_nomination(
            event_db, nomination_db
        )

        self.__nomination_event_manager.raise_exception_if_user_not_owner_or_judge(
            decoded_token.user_id,
            nomination_event_db,
            event_db,
            has_foreign_access(None, decoded_token.role),
        )

        self.__nomination_event_manager.update_nomination_event_info(
            nomination_event_db, nomination_event_update_data
        )
        return {"message": self.__nomination_event_updated_message}

    def get_nomination_event_protocol(
        self,
        background_tasks: BackgroundTasks,
        event_id: int,
        nomination_id: int
    ):
        event_db = self.__event_manager.get_by_id_or_raise_if_not_found(event_id)
        nomination_db = (
            self.__nomination_manager.get_by_id_or_raise_exception_if_not_found(
                nomination_id
            )
        )

        nomination_event_db = self.__get_nomination_event_db(event_id, nomination_id)
        self.__nomination_event_manager.raise_exception_if_not_found(
            nomination_event_db
        )

        return self.__nomination_event_manager.get_nomination_event_protocol(background_tasks, nomination_db, event_db)

    def get_nomination_event_excel_protocol(
        self,
        background_tasks: BackgroundTasks,
        event_id: int,
        nomination_id: int
    ):
        event_db = self.__event_manager.get_by_id_or_raise_if_not_found(event_id)
        nomination_db = (
            self.__nomination_manager.get_by_id_or_raise_exception_if_not_found(nomination_id)
        )
        nomination_event_db = self.__get_nomination_event_db(event_id, nomination_id)
        self.__nomination_event_manager.raise_exception_if_not_found(nomination_event_db)

        nomination_event_criterias = self.__criteria_manager.get_nomination_event_criterias(nomination_event_db)
        nomination_event_criteria_results = self.__criteria_manager.get_nomination_event_criteria_results(nomination_event_db)

        judges = self.__nomination_event_judge_manager.list(nomination_event_db)

        return self.__nomination_event_manager.get_nomination_event_excel_protocol(
            background_tasks, nomination_db, event_db, nomination_event_criterias, nomination_event_criteria_results, judges
        )

    def __get_nomination_event_db(
        self,
        event_id: int,
        nomination_id: int
    ):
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

        return nomination_event_db

    def __get_nomination_event_or_raise_if_no_acces(
        self, event_id: int, nomination_id: int, user_id: int, role: str = ""
    ):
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

        self.__nomination_event_manager.raise_exception_if_user_not_owner_or_judge(
            user_id,
            nomination_event_db,
            event_db,
            has_foreign_access(None, role),
        )

        return nomination_event_db

    def __get_nomination_event_info_common(
        self, nomination_event_db: type(NominationEvent), is_finished: bool = None
    ):
        nomination_name = (
            self.__nomination_manager.get_by_id_or_raise_exception_if_not_found(
                nomination_event_db.nomination_id
            )
        ).name

        judges = [
            UserGetSchema.from_orm(judge_db) for judge_db in nomination_event_db.judges
        ]

        criterias = None
        race_round_amount = None

        if nomination_event_db.type == NominationEventType.time.value:
            race_round_amount = nomination_event_db.race_round_amount

        elif nomination_event_db.type == NominationEventType.criteria.value:
            criterias = nomination_event_db.criterias

        return NominationEventByIdGetSchema(
            nomination_name=nomination_name,
            reglament=nomination_event_db.reglament,
            type=nomination_event_db.type,
            judges=judges,
            registration_finished=nomination_event_db.registration_finished,
            tournament_started=nomination_event_db.tournament_started,
            tournament_finished=(
                is_finished
                if is_finished is not None
                else (
                    nomination_event_db.play_off_stage_finished
                    or nomination_event_db.race_round_stage_finished
                    or nomination_event_db.criteria_stage_finished
                )
            ),
            criterias=criterias,
            race_round_amount=race_round_amount,
        )
