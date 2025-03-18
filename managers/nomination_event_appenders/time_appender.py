from sqlalchemy.ext.asyncio import AsyncSession

from db.crud.nomination_event.nomination_event import (
    append_nomination_for_event_time_db,
)
from db.schemas.nomination_event.append_nomination_event_time import (
    AppendNominationEventTimeSchema,
)
from managers.nomination_event import NominationEventManager
from managers.nomination_event_appenders.appender import NominationEventAppender


class TimeNominationEventAppender:
    def __init__(self, db: AsyncSession, appender: NominationEventAppender):
        self.__db = db
        self.__appender = appender

        self.__nomination_event_manager = NominationEventManager(self.__db)

    async def append(self, nomination_event: AppendNominationEventTimeSchema):
        self.__nomination_event_manager.raise_exception_if_nomination_event_time_race_round_amount_invalid(
            nomination_event.race_round_amount
        )
        await append_nomination_for_event_time_db(
            self.__db,
            self.__appender.nomination_db,
            self.__appender.event_db,
            self.__appender.user_db,
            self.__appender.judges_db,
            nomination_event,
        )
