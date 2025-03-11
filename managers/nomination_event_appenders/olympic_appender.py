from sqlalchemy.orm import Session
from starlette.responses import Response

from db.crud.nomination_event.nomination_event import (
    append_nomination_for_event_olympic_db,
)
from db.schemas.nomination_event.append_nomination_event_olympic import (
    AppendNominationEventOlympicSchema,
)
from managers.nomination_event_appenders.appender import NominationEventAppender


class OlympicNominationEventAppender:
    def __init__(self, db: Session, appender: NominationEventAppender):
        self.__db = db
        self.__appender = appender

    async def append(
        self,
        nomination_event: AppendNominationEventOlympicSchema,
    ):
        await append_nomination_for_event_olympic_db(
            self.__db,
            self.__appender.nomination_db,
            self.__appender.event_db,
            self.__appender.user_db,
            self.__appender.judges_db,
            nomination_event,
        )
