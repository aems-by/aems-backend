from sqlalchemy.ext.asyncio import AsyncSession
from starlette.responses import Response

from db.schemas.nomination_event.nomination_event_type import NominationEventType
from db.schemas.nomination_event.time_nomination_event import TimeNominationEventSchema
from db.schemas.race_round.race_round_create import RaceRoundSetSchema
from managers.event import EventManager
from managers.nomination import NominationManager
from managers.nomination_event import NominationEventManager
from managers.race_round import RaceRoundManager
from utils.retriever_util import Retriever


class RaceRoundService:

    def __init__(self, db: AsyncSession):
        self.__retriever = Retriever(db)
        self.__race_round_manager = RaceRoundManager(db)
        self.__nomination_event_manager = NominationEventManager(db)
        self.__event_manger = EventManager(db)
        self.__nomination_manager = NominationManager(db)

        self.__race_round_result_set_message = "race round result set"

    async def get_race_rounds(
        self,
        nomination_event: TimeNominationEventSchema,
    ):
        event_db = await self.__event_manger.get_by_id_or_raise_if_not_found(
            nomination_event.event_id
        )
        nomination_db = (
            await self.__nomination_manager.get_by_id_or_raise_exception_if_not_found(
                nomination_event.nomination_id
            )
        )
        nomination_event_db = (
            await self.__nomination_event_manager.get_nomination_event_or_raise_if_not_found(
                nomination_db, event_db, NominationEventType.time
            )
        )
        return await self.__race_round_manager.get_race_rounds(nomination_event_db)

    async def set_race_rounds(
        self, response: Response, token: str, race_round: RaceRoundSetSchema
    ):

        decoded_token, user_db, event_db, nomination_db, nomination_event_db = (
            await self.__retriever.get_decoded_token_user_nomination_event_nomination_event(
                response,
                token,
                race_round.nomination_event.to_nomination_event_schema(),
            )
        )
        self.__nomination_event_manager.raise_exception_if_user_not_in_judge_command(
            nomination_event_db, user_db
        )

        time_since_finish = self.__nomination_event_manager.get_adjusted_time_difference(nomination_event_db.stage_finished_datetime)
        self.__nomination_event_manager.raise_exception_if_race_tournament_finished(
            nomination_event_db, time_since_finish
        )

        race_round_db = self.__race_round_manager.get_race_round_by_id_or_raise_exception_if_not_found(
            nomination_event_db, race_round.race_round_id
        )
        await self.__race_round_manager.set_race_round(race_round_db, race_round)
        return {"message": self.__race_round_result_set_message}

    async def set_race_rounds_in_bulk(
        self, response: Response, token: str, race_rounds: list[RaceRoundSetSchema]
    ):
        for race in race_rounds:
            await self.set_race_rounds(response, token, race)

        return {"message": self.__race_round_result_set_message}
