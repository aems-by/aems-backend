from sqlalchemy.orm import Session
from starlette.responses import Response

from db.schemas.criteria.criteria_set_result import CriteriaSetResultSchema
from db.schemas.nomination_event.criteria_nomination_event import (
    CriteriaNominationEventSchema,
)
from db.schemas.nomination_event.nomination_event_type import NominationEventType
from managers.criteria_manager import CriteriaManager
from managers.event import EventManager
from managers.nomination import NominationManager
from managers.nomination_event import NominationEventManager
from managers.team import TeamManager
from managers.team_nomination_event import TeamNominationEventManager
from managers.tournament import TournamentManager
from utils.retriever_util import Retriever


class CriteriaService:

    def __init__(self, db: Session):
        self.__db = db

        self.__retriever = Retriever(db)
        self.__criteria_manager = CriteriaManager(db)
        self.__nomination_event_manager = NominationEventManager(db)
        self.__team_nomination_event_manager = TeamNominationEventManager(db)
        self.__team_manager = TeamManager(db)
        self.__tournament_manager = TournamentManager(db)
        self.__event_manger = EventManager(db)
        self.__nomination_manager = NominationManager(db)

        self.__criteria_result_set_message = "criteria result set"

    def get_nomination_event_criterias(
        self,
        response: Response,
        token: str,
        nomination_event: CriteriaNominationEventSchema,
    ):
        decoded_token, user_db, event_db, nomination_db, nomination_event_db = (
            self.__retriever.get_decoded_token_user_nomination_event_nomination_event_check_judge_in_command(
                response, token, nomination_event
            )
        )
        self.__nomination_event_manager.raise_exception_if_user_not_in_judge_command(
            nomination_event_db, user_db
        )
        return self.__criteria_manager.get_nomination_event_criterias(
            nomination_event_db
        )

    def get_nomination_event_criteria_results(
        self,
        nomination_event: CriteriaNominationEventSchema,
    ):
        event_db = self.__event_manger.get_by_id_or_raise_if_not_found(
            nomination_event.event_id
        )
        nomination_db = (
            self.__nomination_manager.get_by_id_or_raise_exception_if_not_found(
                nomination_event.nomination_id
            )
        )
        nomination_event_db = (
            self.__nomination_event_manager.get_nomination_event_or_raise_if_not_found(
                nomination_db, event_db, NominationEventType.criteria
            )
        )
        return self.__criteria_manager.get_nomination_event_criteria_results(
            nomination_event_db
        )

    def set_nomination_event_teams_criteria_result(
        self,
        response: Response,
        token: str,
        nomination_event_criteria: CriteriaSetResultSchema,
    ):
        decoded_token, user_db, event_db, nomination_db, nomination_event_db = (
            self.__retriever.get_decoded_token_user_nomination_event_nomination_event_check_judge_in_command(
                response, token, nomination_event_criteria.nomination_event
            )
        )
        self.__nomination_event_manager.raise_exception_if_user_not_in_judge_command(
            nomination_event_db, user_db
        )
        team_db = self.__team_manager.get_by_id_or_raise_if_not_found(
            nomination_event_criteria.team_id
        )
        criteria_db = self.__criteria_manager.get_by_id_or_raise_exception_if_not_found(
            nomination_event_criteria.criteria_id
        )
        self.__team_nomination_event_manager.raise_exception_if_team_not_in_event_nomination(
            team_db, nomination_event_db
        )
        self.__criteria_manager.raise_exception_if_criteria_not_in_nomination_event(
            nomination_event_db, criteria_db
        )
        self.__criteria_manager.raise_exception_if_score_wrong(
            criteria_db, nomination_event_criteria.score
        )
        self.__tournament_manager.raise_exception_if_criteria_stage_finished(
            nomination_event_db
        )

        team_criteria_db = self.__criteria_manager.get_team_criteria(
            team_db, criteria_db
        )
        self.__criteria_manager.set_criteria_result(
            team_criteria_db, nomination_event_criteria.score
        )
        return {"message": self.__criteria_result_set_message}

    def set_nomination_event_teams_criteria_result_in_bulk(
        self,
        response: Response,
        token: str,
        nomination_event_criterias: list[CriteriaSetResultSchema]
    ):
        for nomination_event_criteria in nomination_event_criterias:
            self.set_nomination_event_teams_criteria_result(
                response, token, nomination_event_criteria
            )

        return {"message": self.__criteria_result_set_message}
