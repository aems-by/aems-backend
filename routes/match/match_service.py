from sqlalchemy.orm import Session
from db.schemas.nomination_event.nomination_event_type import NominationEventType
from db.schemas.tournament.olympic_tournament_status import OlympicTournamentStatus
from starlette.responses import Response

from db.models.nomination_event import NominationEvent
from db.models.user import User
from db.schemas.match.set_bracket_match_result_schema import SetBracketMatchResultSchema
from db.schemas.match.set_group_match_result_schema import SetGroupMatchResultSchema
from db.schemas.nomination_event.olympyc_nomination_event import (
    OlympicNominationEventSchema,
)
from managers.event import EventManager
from managers.match import MatchManager
from managers.nomination import NominationManager
from managers.nomination_event import NominationEventManager
from managers.team import TeamManager
from managers.token import TokenManager
from managers.tournament import TournamentManager
from utils.retriever_util import Retriever
from utils.validation_util import Validator


class MatchService:
    __db: Session

    def __init__(self, db: Session):
        self.__db = db

        self.__event_manager = EventManager(db)
        self.__nomination_manager = NominationManager(db)
        self.__nomination_event_manager = NominationEventManager(db)
        self.__token_manager = TokenManager(db)
        self.__match_manager = MatchManager(db)
        self.__team_manager = TeamManager(db)
        self.__tournament_manger = TournamentManager(db)
        self.__event_manger = EventManager(db)

        self.__validator = Validator(db)
        self.__retriever = Retriever(db)

        self.__match_result_set_message = "match result set"

    def set_group_match_result(
        self, response: Response, token: str, data: SetGroupMatchResultSchema
    ):
        decoded_token, user_db, event_db, nomination_db, nomination_event_db = (
            self.__retriever.get_decoded_token_user_nomination_event_nomination_event(
                response, token, data.nomination_event.to_nomination_event_schema()
            )
        )
        self.__set_group_match_result(data, nomination_event_db, user_db)
        return {"message": self.__match_result_set_message}

    def set_group_match_result_in_bulk(
        self, response: Response, token: str, data: list[SetGroupMatchResultSchema]
    ):
        decoded_token, user_db, event_db, nomination_db, nomination_event_db = (
            self.__retriever.get_decoded_token_user_nomination_event_nomination_event(
                response, token, data[0].nomination_event.to_nomination_event_schema()
            )
        )

        for group_match in data:
            self.__set_group_match_result(group_match, nomination_event_db, user_db)

        return {"message": self.__match_result_set_message}

    def set_bracket_match_result(
        self, response: Response, token: str, data: SetBracketMatchResultSchema
    ):
        decoded_token, user_db, event_db, nomination_db, nomination_event_db = (
            self.__retriever.get_decoded_token_user_nomination_event_nomination_event(
                response, token, data.nomination_event.to_nomination_event_schema()
            )
        )
        self.__set_bracket_match_result(data, nomination_event_db, user_db)
        return {"message": self.__match_result_set_message}

    def set_bracket_match_result_in_bulk(
        self, response: Response, token: str, data: list[SetBracketMatchResultSchema]
    ):
        decoded_token, user_db, event_db, nomination_db, nomination_event_db = (
            self.__retriever.get_decoded_token_user_nomination_event_nomination_event(
                response, token, data[0].nomination_event.to_nomination_event_schema()
            )
        )

        for bracket_match in data:
            self.__set_bracket_match_result(bracket_match, nomination_event_db, user_db)

        return {"message": self.__match_result_set_message}

    def get_group_matches(
        self,
        nomination_event: OlympicNominationEventSchema,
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
                nomination_db, event_db, NominationEventType.olympic
            )
        )
        return self.__match_manager.get_group_matches(nomination_event_db)

    def get_bracket_matches(
        self,
        nomination_event: OlympicNominationEventSchema,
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
                nomination_db, event_db, NominationEventType.olympic
            )
        )

        self.__tournament_manger.raise_exception_if_play_off_stage_not_started(
            nomination_event_db
        )

        return self.__match_manager.get_bracket_matches(nomination_event_db)

    def get_tournament_status(self, nomination_event: OlympicNominationEventSchema):
        nomination_db = self.__nomination_manager.get_by_id_or_raise_exception_if_not_found(nomination_event.nomination_id)
        event_db = self.__event_manager.get_by_id_or_raise_if_not_found(nomination_event.event_id)

        nomination_event_db = self.__nomination_event_manager.get_nomination_event_or_raise_if_not_found(
            nomination_db, event_db, NominationEventType.olympic
        )
        return OlympicTournamentStatus.from_orm(nomination_event_db)

    def get_playoff_results(self, nomination_event: OlympicNominationEventSchema):
        nomination_event_schema = nomination_event.to_nomination_event_schema()
        retriever = Retriever(self.__db)
        nomination_event_db = retriever.get_event_nomination_nomination_event(nomination_event_schema)[2]

        return self.__match_manager.get_playoff_results(nomination_event_db)

    def __set_group_match_result(
        self,
        data: SetGroupMatchResultSchema,
        nomination_event_db: NominationEvent,
        user_db: User,
    ):
        match_db = self.__match_manager.get_group_match_or_raise_if_not_found(
            data.match_id
        )
        self.__match_manager.raise_exception_if_match_not_related_to_nomination_event(
            nomination_event_db, match_db
        )

        time_since_finish = self.__nomination_event_manager.get_adjusted_time_difference(nomination_event_db.group_stage_finished_datetime)
        self.__nomination_event_manager.raise_exception_if_group_stage_datetime_finished(
            nomination_event_db, time_since_finish
        )

        self.__match_manager.set_group_match_result(user_db, match_db, data)

    def __set_bracket_match_result(
        self,
        data: SetBracketMatchResultSchema,
        nomination_event_db: NominationEvent,
        user_db: User,
    ):
        match_db = self.__match_manager.get_group_match_or_raise_if_not_found(
            data.match_id
        )

        winner_id = match_db.team1_id if data.team1_score >= data.team2_score else match_db.team2_id
        team_db = self.__team_manager.get_by_id_or_raise_if_not_found(winner_id)

        self.__match_manager.raise_exception_if_match_not_related_to_nomination_event(
            nomination_event_db, match_db
        )
        self.__match_manager.raise_exception_if_winner_not_in_match(match_db, team_db)

        time_since_finish = self.__nomination_event_manager.get_adjusted_time_difference(nomination_event_db.stage_finished_datetime)
        self.__nomination_event_manager.raise_exception_if_play_off_stage_datetime_finished(
            nomination_event_db, time_since_finish
        )

        self.__tournament_manger.raise_exception_if_play_off_stage_not_started(
            nomination_event_db
        )
        self.__match_manager.raise_exception_if_prev_match_was_not_judged(
            nomination_event_db, match_db
        )
        self.__match_manager.set_bracket_match_result(user_db, match_db, team_db, data.team1_score, data.team2_score)
