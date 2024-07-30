from sqlalchemy.orm import Session
from starlette.responses import Response

from db.schemas.nomination_event.nomination_event import NominationEventSchema
from db.schemas.nomination_event.nomination_event_type import NominationEventType
from db.schemas.nomination_event.time_nomination_event import TimeNominationEventSchema
from db.schemas.race_round.race_round_create import RaceRoundSetSchema
from db.schemas.race_round.race_round_update import RaceRoundUpdateSchema
from managers.nomination_event import NominationEventManager
from managers.participant import ParticipantManager
from managers.race_round import RaceRoundManager
from managers.team import TeamManager
from managers.team_nomination_event import TeamNominationEventManager
from managers.team_participant import TeamParticipantManager
from managers.token import TokenManager
from utils.retriever_util import Retriever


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

        self.__race_round_result_set_message = "Race round result set"

    def get_race_rounds(
            self,
            response: Response,
            token: str,
            nomination_event: TimeNominationEventSchema
    ):
        decoded_token, user_db, event_db, nomination_db, nomination_event_db = \
            self.__retriever.get_decoded_token_user_nomination_event_nomination_event_check_judge_in_command(
                response,
                token,
                nomination_event
            )
        self.__nomination_event_manager.raise_exception_if_user_not_in_judge_command(
            nomination_event_db,
            user_db
        )
        return self.__race_round_manager.get_race_rounds(nomination_event_db)

    def set_race_rounds(self, response: Response, token: str, race_round: RaceRoundSetSchema):

        decoded_token, user_db, event_db, nomination_db, nomination_event_db = \
            self.__retriever.get_decoded_token_user_nomination_event_nomination_event(
                response,
                token,
                race_round.nomination_event.to_nomination_event_schema()
            )
        self.__nomination_event_manager.raise_exception_if_user_not_in_judge_command(
            nomination_event_db,
            user_db
        )

        race_round_db = self.__race_round_manager.get_race_round_by_id_or_raise_exception_if_not_found(
            nomination_event_db,
            race_round.race_round_id
        )
        self.__race_round_manager.set_race_round(race_round_db, race_round)
        return {"message": self.__race_round_result_set_message}
