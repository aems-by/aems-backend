from sqlalchemy.orm import Session
from starlette.responses import Response

from db.schemas.nomination_event.nomination_event_type import NominationEventType
from db.schemas.nomination_event.time_nomination_event import TimeNominationEventSchema
from db.schemas.race_round.race_round_create import RaceRoundSetSchema
from managers.event import EventManager
from managers.nomination import NominationManager
from managers.nomination_event import NominationEventManager
from managers.participant import ParticipantManager
from managers.race_round import RaceRoundManager
from managers.team import TeamManager
from managers.team_nomination_event import TeamNominationEventManager
from managers.team_participant import TeamParticipantManager
from utils.retriever_util import Retriever
from utils.ip_access import has_foreign_access


class RaceRoundService:

    def __init__(self, db: Session):
        self.__db = db

        self.__retriever = Retriever(db)
        self.__race_round_manager = RaceRoundManager(db)
        self.__nomination_event_manager = NominationEventManager(db)
        self.__team_manager = TeamManager(db)
        self.__team_nomination_event_manager = TeamNominationEventManager(db)
        self.__team_participant_manager = TeamParticipantManager(db)
        self.__participant_manager = ParticipantManager(db)
        self.__event_manger = EventManager(db)
        self.__nomination_manager = NominationManager(db)

        self.__race_round_result_set_message = "race round result set"

    def get_race_rounds(
        self,
        nomination_event: TimeNominationEventSchema,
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
                nomination_db, event_db, NominationEventType.time
            )
        )
        return self.__race_round_manager.get_race_rounds(nomination_event_db)

    def set_race_rounds(
        self, response: Response, token: str, race_round: RaceRoundSetSchema
    ):

        decoded_token, user_db, event_db, nomination_db, nomination_event_db = (
            self.__retriever.get_decoded_token_user_nomination_event_nomination_event(
                response,
                token,
                race_round.nomination_event.to_nomination_event_schema(),
            )
        )
        self.__nomination_event_manager.raise_exception_if_user_not_in_judge_command(
            nomination_event_db,
            user_db,
            has_foreign_access(None, user_db.role),
        )

        time_since_finish = self.__nomination_event_manager.get_adjusted_time_difference(nomination_event_db.stage_finished_datetime)
        self.__nomination_event_manager.raise_exception_if_race_tournament_finished(
            nomination_event_db, time_since_finish
        )

        race_round_db = self.__race_round_manager.get_race_round_by_id_or_raise_exception_if_not_found(
            nomination_event_db, race_round.race_round_id
        )
        self.__race_round_manager.set_race_round(race_round_db, race_round)
        return {"message": self.__race_round_result_set_message}

    def set_race_rounds_in_bulk(
        self, response: Response, token: str, race_rounds: list[RaceRoundSetSchema]
    ):
        for race in race_rounds:
            self.set_race_rounds(response, token, race)

        return {"message": self.__race_round_result_set_message}
