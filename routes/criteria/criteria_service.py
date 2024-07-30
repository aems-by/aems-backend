from sqlalchemy.orm import Session
from starlette.responses import Response

from db.schemas.nomination_event.criteria_nomination_event import CriteriaNominationEventSchema
from managers.criteria_manager import CriteriaManager
from managers.nomination_event import NominationEventManager
from utils.retriever_util import Retriever


class CriteriaService:

    def __init__(self, db: Session):
        self.__db = db

        self.__retriever = Retriever(db)
        self.__criteria_manager = CriteriaManager(db)
        self.__nomination_event_manager = NominationEventManager(db)

    def get_nomination_event_criterias(
            self,
            response: Response,
            token: str,
            nomination_event: CriteriaNominationEventSchema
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
        return self.__criteria_manager.get_nomination_event_criterias(nomination_event_db)

    def get_nomination_event_criteria_results(
            self,
            response: Response,
            token: str,
            nomination_event: CriteriaNominationEventSchema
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
        return self.__criteria_manager.get_nomination_event_criteria_results(nomination_event_db)