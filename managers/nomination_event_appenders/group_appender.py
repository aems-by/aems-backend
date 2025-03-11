from sqlalchemy.ext.asyncio import AsyncSession

from db.crud.nomination_event.nomination_event import append_nomination_for_event_group_db
from db.schemas.nomination_event.append_nomination_event_group import (
    AppendNominationEventGroupSchema,
)
from managers.nomination_event_appenders.appender import NominationEventAppender


class GroupNominationEventAppender:
    def __init__(self, db: AsyncSession, appender: NominationEventAppender):
        self.__db = db
        self.__appender = appender

    async def append(
        self,
        nomination_event: AppendNominationEventGroupSchema,
    ):
        await append_nomination_for_event_group_db(
            self.__db,
            self.__appender.nomination_db,
            self.__appender.event_db,
            self.__appender.user_db,
            self.__appender.judges_db,
            nomination_event,
        )
