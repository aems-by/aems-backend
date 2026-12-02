from db.crud.criteria.criteria import delete_criteria_from_nomination_db, update_criteria_in_db
from db.models.criteria import Criteria
from db.schemas.criteria.criteria_create import CriteriaCreateSchema
from fastapi import HTTPException, BackgroundTasks
from pydantic import EmailStr
from sqlalchemy.orm import Session
from starlette import status
from datetime import datetime, timezone, timedelta

from db.crud.nomination_event.nomination_event import (
    add_criteria_to_existing_nomination_db,
    check_if_nomination_has_participants_db,
    get_nomination_event_by_id_db,
    get_nominations_event_participant_count_db,
    delete_nomination_event_db,
    close_registration_nomination_event_db,
    open_registration_nomination_event_db,
    get_nomination_event_db,
    get_judge_command_ids_db,
    get_all_nominations_events_teams_participants_db,
    get_nominations_events_teams_participants_by_owner_db,
    save_update_nomination_event_db,
    teams_participants_by_nomination_event_id_db,
    get_nomination_events_by_nomination_event_db,
    update_nomination_event_db,
)
from db.crud.participant_nomination_event.participant_nomination_event import (
    get_participants_of_nomination_event_db,
    get_participants_of_nomination_event_exclude_team_db,
)
from db.models.event import Event
from db.models.nomination import Nomination
from db.models.nomination_event import NominationEvent
from db.models.participant import Participant
from db.models.team import Team
from db.models.user import User
from db.schemas.nomination_event.nomination_event_participant_count import (
    NominationEventParticipantCountSchema,
)
from db.schemas.nomination_event.nomination_event_type import NominationEventType
from db.schemas.nomination_event.update_nomination_event_by_id_schema import (
    NominationEventByIdUpdateSchema,
)
from managers.criteria_manager import CriteriaManager
from managers.event import EventManager
from managers.nomination import NominationManager
from managers.team import TeamManager
from utils.excel.excel_participants_manager import ExcelParticipantsManager
from utils.excel.excel_protocol_manager import ExcelProtocolManager
from utils.protocol import Protocol


class NominationEventManager:
    __db: Session

    def __init__(self, db: Session):

        self.__db = db

        self.__team_manager = TeamManager(db)
        self.__nomination_manager = NominationManager(db)
        self.__event_manager = EventManager(db)
        self.__criteria_manager = CriteriaManager(db)

        self.__nomination_event_does_not_exist_error = "nomination event does not exist"
        self.__nomination_event_already_exist_error = "nomination event already exist"
        self.__tournament_already_started_error = "tournament already started"
        self.__tournament_started_error = "tournament started"
        self.__tournament_not_started_error = "tournament not started"
        self.__wrong_nomination_event_type_error = "wrong nomination event type"
        self.__participant_not_in_nomination_event = (
            "participant not in nomination event"
        )
        self.__no_participants_error = "there are no participants in the nomination"
        self.__registration_finished_error = "registration finished"
        self.__participant_already_in_nomination_event = (
            "participant already in nomination event"
        )
        self.__user_not_in_judge_command_error = "you are not in judge command"
        self.__invalid_race_round_length = "race round length should be at least 1"
        self.__race_tournament_finished_error = "race tournament finished"
        self.__group_stage_finished_error = "group stage is finished"
        self.__play_off_stage_already_finished_error = "play off stage already finished"
        self.__user_not_judge_or_owner = "you are not judge or owner"
        self.__wrong_owner_error = "this nomination_event is not yours"

    def get(
        self,
        nomination_db: type(Nomination),
        event_db: type(Event),
        type_: NominationEventType,
    ):
        nomination_event_db = get_nomination_event_db(
            self.__db, nomination_db, event_db, type_
        )
        return nomination_event_db

    def get_by_event_nomination(
        self, event_db: type(Event), nomination_db: type(Nomination)
    ):
        return get_nomination_events_by_nomination_event_db(
            self.__db, event_db, nomination_db
        )

    def get_nomination_event_or_raise_if_not_found(
        self,
        nomination_db: type(Nomination),
        event_db: type(Event),
        type_: NominationEventType,
    ):
        nomination_event_db = self.get(nomination_db, event_db, type_)
        self.raise_exception_if_not_found(nomination_event_db)
        return nomination_event_db

    def get_nominations_event_participant_count(
        self, event_db: type(Event)
    ) -> list[NominationEventParticipantCountSchema]:
        return get_nominations_event_participant_count_db(self.__db, event_db)

    def get_all_nominations_events_teams_participants(
        self, offset: int, limit: int
    ) -> list:
        nominations_events = get_all_nominations_events_teams_participants_db(
            self.__db, offset, limit
        )
        return nominations_events

    def get_nominations_events_teams_participants_by_owner(
        self, offset: int, limit: int, owner_id: int
    ) -> list:
        nominations_events = get_nominations_events_teams_participants_by_owner_db(
            self.__db, offset, limit, owner_id
        )
        return nominations_events

    def delete(self, nomination_event_db: type(NominationEvent)):
        delete_nomination_event_db(self.__db, nomination_event_db)

    def close_registration(self, nomination_event_db: type(NominationEvent)):
        close_registration_nomination_event_db(self.__db, nomination_event_db)

    def open_registration(self, nomination_event_db: type(NominationEvent)):
        open_registration_nomination_event_db(self.__db, nomination_event_db)

    def get_nomination_event_participant_emails(
        self, nomination_event_db: type(NominationEvent)
    ):
        return set(
            participant_db.email
            for participant_db in get_participants_of_nomination_event_db(
                self.__db, nomination_event_db
            )
        )

    def teams_participants_by_nomination_event_id(
        self,
        related: bool,
        nomination_event_db: type(NominationEvent),
        user_id: int,
        team_id: int = None,
    ):
        return teams_participants_by_nomination_event_id_db(
            self.__db, related, nomination_event_db, user_id, team_id
        )

    def update_nomination_event_info(
        self,
        nomination_event_db: type(NominationEvent),
        nomination_event_update_data: NominationEventByIdUpdateSchema,
    ):
        update_nomination_event_db(
            self.__db, nomination_event_db, nomination_event_update_data
        )

    def get_nomination_event_protocol(
        self,
        background_tasks: BackgroundTasks,
        nomination_db: type(Nomination),
        event_db: type(Event)
    ):
        protocol = Protocol(self.__db, nomination_db, event_db)
        return protocol.get_protocol(background_tasks)

    def get_nomination_event_excel_protocol(
        self,
        background_tasks: BackgroundTasks,
        nomination_db: type(Nomination),
        event_db: type(Event),
        nomination_event_criterias,
        nomination_event_criteria_results,
        judges
    ):
        excel_manager = ExcelProtocolManager(
            nomination_event_criteria_results,
            judges,
            nomination_db,
            event_db,
            nomination_event_criterias
        )
        return excel_manager.generate_excel(background_tasks)

    def teams_participants_excel_by_nomination_event_id(
        self,
        background_tasks: BackgroundTasks,
        nomination_db: type(Nomination),
        event_db: type(Event),
        team_participants_data,
        judges
    ):
        excel_manager = ExcelParticipantsManager(team_participants_data, judges, nomination_db, event_db)
        return excel_manager.generate_excel(background_tasks)

    def delete_criteria_from_nomination(
        self, criteria_id: int
    ):
        criteria_db = self.__criteria_manager.get_by_id_or_raise_exception_if_not_found(criteria_id)
        delete_criteria_from_nomination_db(self.__db, criteria_db)

    def update_criteria_in_nomination(
            self, nomination_event_db: NominationEvent, criteria_list: list[CriteriaCreateSchema]
    ):
        existing_criteria_ids = {criteria.id for criteria in nomination_event_db.criterias}

        criteria_to_delete = [
            criteria for criteria in nomination_event_db.criterias if criteria.id not in {c.id for c in criteria_list}
        ]
        for criteria in criteria_to_delete:
            delete_criteria_from_nomination_db(self.__db, criteria)

        for criteria in criteria_list:
            if criteria.id and criteria.id in existing_criteria_ids:
                self.update_criteria(criteria)
            elif criteria.id is None:
                self.add_criteria_to_existing_nomination(nomination_event_db, criteria)

    def update_criteria(self, criteria: CriteriaCreateSchema):
        criteria_db = self.__criteria_manager.get_by_id_or_raise_exception_if_not_found(criteria.id)
        update_criteria_in_db(self.__db, criteria_db, criteria)

    def add_criteria_to_existing_nomination(
            self, nomination_event_db: NominationEvent, criteria: CriteriaCreateSchema
    ):
        new_criteria = Criteria(**criteria.model_dump())
        add_criteria_to_existing_nomination_db(self.__db, nomination_event_db, new_criteria)

    def edit_number_of_race_rounds(
        self, nomination_event_db: NominationEvent, rounds_num: int
    ):
        self.raise_exception_if_nomination_event_time_race_round_amount_invalid(
            rounds_num
        )

        nomination_event_db.race_round_amount = rounds_num
        save_update_nomination_event_db(self.__db, nomination_event_db)

    def get_adjusted_time_difference(self, stage_finished: datetime) -> timedelta:
        now = datetime.now(timezone.utc)
        if stage_finished is None:
            return timedelta(0)
        if stage_finished.tzinfo is None:
            stage_finished = stage_finished.replace(tzinfo=timezone.utc)

        time_difference = now - stage_finished
        return time_difference

    def get_by_nomination_id_event_id_or_raise_if_not_found(self, event_id: int, nomination_id: int):
        nomination_event_db = get_nomination_event_by_id_db(self.__db, event_id, nomination_id)
        self.raise_exception_if_not_found(nomination_event_db)
        return nomination_event_db

    def raise_exception_if_participant_not_in_nomination_event(
        self, participant_email: EmailStr, nomination_event_db: type(NominationEvent)
    ):
        nomination_event_participant_emails = (
            self.get_nomination_event_participant_emails(nomination_event_db)
        )

        if participant_email not in nomination_event_participant_emails:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail={"error": self.__participant_not_in_nomination_event},
            )

    def raise_exception_if_exists(self, nomination_event_db: type(NominationEvent)):
        if nomination_event_db:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail={"error": self.__nomination_event_already_exist_error},
            )

    def raise_exception_if_tournament_started(
        self, nomination_event_db: type(NominationEvent)
    ):
        if nomination_event_db.tournament_started:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail={"error": self.__tournament_started_error},
            )

    def raise_exception_if_tournament_not_started(
        self, nomination_event_db: type(NominationEvent)
    ):
        if not nomination_event_db.tournament_started:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail={"error": self.__tournament_not_started_error},
            )

    def raise_exception_if_participant_in_nomination_event(
        self,
        team_db: Team,
        participant_db: type(Participant),
        nomination_event_db: type(NominationEvent),
    ):
        nomination_event_participant_emails = (
            get_participants_of_nomination_event_exclude_team_db(
                self.__db, team_db, nomination_event_db
            )
        )
        if participant_db.email in nomination_event_participant_emails:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail={"error": self.__participant_already_in_nomination_event},
            )

    def raise_exception_if_registration_finished(
        self, nomination_event_db: type(NominationEvent)
    ):
        if nomination_event_db.registration_finished:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail={"error": self.__registration_finished_error},
            )

    def raise_exception_if_user_not_in_judge_command(
        self,
        nomination_event_db: type(NominationEvent),
        user_db: type(User),
        foreign_access: bool = False,
    ):
        judge_command_ids = get_judge_command_ids_db(nomination_event_db)
        # администратор с адреса полного доступа проходит в любую
        # судейскую команду чужого мероприятия
        if user_db.role == "admin" and foreign_access:
            return
        if user_db.id not in judge_command_ids:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail={"error": self.__user_not_in_judge_command_error},
            )

    def raise_exception_if_nomination_event_time_race_round_amount_invalid(
        self, race_round_amount: int
    ):
        if race_round_amount is None or race_round_amount <= 0:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail={"error": self.__invalid_race_round_length},
            )

    def raise_exception_if_group_stage_datetime_finished(
        self, nomination_event_db: type(NominationEvent), time_since_finish: timedelta
    ):
        if nomination_event_db.group_stage_finished and time_since_finish > timedelta(minutes=30):
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail={"error": self.__group_stage_finished_error},
            )

    def raise_exception_if_play_off_stage_datetime_finished(
        self, nomination_event_db: type(NominationEvent), time_since_finish: timedelta
    ):
        if nomination_event_db.play_off_stage_finished and time_since_finish > timedelta(minutes=30):
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail={"error": self.__play_off_stage_already_finished_error},
            )

    def raise_exception_if_race_tournament_finished(
        self, nomination_event_db: type(NominationEvent), time_since_finish: timedelta
    ):
        if nomination_event_db.race_round_stage_finished and time_since_finish > timedelta(minutes=30):
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail={"error": self.__race_tournament_finished_error},
            )

    def raise_exception_if_not_found(self, nomination_event_db: type(NominationEvent)):
        if not nomination_event_db:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail={"error": self.__nomination_event_does_not_exist_error},
            )

    def raise_exception_if_no_participants(
        self, nomination_event_db: type(NominationEvent)
    ):
        has_paricipants = check_if_nomination_has_participants_db(
            self.__db, nomination_event_db.id
        )

        if not has_paricipants:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail={"error": self.__no_participants_error},
            )

    def raise_exception_if_user_not_owner_or_judge(
        self,
        user_id: int,
        nomination_event_db: NominationEvent,
        event_db: Event,
        foreign_access: bool = False,
    ):
        # foreign_access — администратор с адреса полного доступа
        if (
            user_id in get_judge_command_ids_db(nomination_event_db)
            or event_db.owner_id == user_id
            or foreign_access
        ):
            return
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail={"error": self.__user_not_judge_or_owner},
        )

    def raise_exception_if_nomination_owner_or_event_owner_wrong(
            self,
            event_db: type(Event),
            nomination_db: type(Nomination),
            user_id: int,
            foreign_access: bool = False,
    ):
        # foreign_access — администратор с адреса полного доступа
        if (
            event_db.owner_id == user_id
            or nomination_db.owner_id == user_id
            or foreign_access
        ):
            return
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail={"error": self.__wrong_owner_error},
        )
