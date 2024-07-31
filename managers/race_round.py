from fastapi import HTTPException
from sqlalchemy.orm import Session
from starlette import status
from starlette.responses import Response

from db.crud.race_round.race_round import get_race_rounds_db, set_race_round_result_db, get_race_rounds_full_info_db
from db.crud.team_nomination_event.team_nomination_event import get_nomination_event_teams_db
from db.models.nomination_event import NominationEvent
from db.models.participant import Participant
from db.models.race_round import RaceRound
from db.models.team import Team
from db.schemas.race_round.race_round_result import RaceRoundResultSchema
from db.schemas.race_round.race_round_create import RaceRoundSetSchema
from db.schemas.race_round.race_round_update import RaceRoundUpdateSchema


class RaceRoundManager:

    def __init__(self, db: Session):
        self.__db = db

        self.__race_round_not_found_error = "race round not found"

    def get_race_rounds(
            self,
            nomination_event_db: type(NominationEvent)
    ):
        return get_race_rounds_full_info_db(self.__db, nomination_event_db)


    def set_race_round(
            self,
            race_round_db: type(RaceRound),
            race_round: RaceRoundSetSchema
    ):
        set_race_round_result_db(self.__db, race_round_db, race_round)

    def get_race_round_from_list_or_none(self, nomination_event_db: type(NominationEvent), race_round_id: int):
        for race_round_db in nomination_event_db.race_rounds:
            if race_round_db.id == race_round_id:
                return race_round_db
        return None

    def get_race_round_by_id_or_raise_exception_if_not_found(
            self,
            nomination_event_db: type(NominationEvent),
            race_round_id: int
    ):
        race_round_db = self.get_race_round_from_list_or_none(nomination_event_db, race_round_id)
        self.raise_exception_if_race_round_not_found(race_round_db)
        return race_round_db

    def raise_exception_if_race_round_not_found(self, race_round_db: type(RaceRound) | None):
        if race_round_db is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail={"error": self.__race_round_not_found_error}
            )
