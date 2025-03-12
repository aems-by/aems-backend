from sqlalchemy.ext.asyncio import AsyncSession
from starlette.responses import Response

from db.crud.nomination_event.nomination_event import (
    append_nomination_for_event_criteria_db,
)
from db.schemas.nomination_event.append_nomination_event_criteria import (
    AppendNominationEventCriteriaSchema,
)
from managers.criteria_manager import CriteriaManager
from managers.nomination_event_appenders.appender import NominationEventAppender


class CriteriaNominationEventAppender:
    def __init__(self, db: AsyncSession, appender: NominationEventAppender):
        self.__db = db
        self.__appender = appender

        self.__criteria_manager = CriteriaManager(db)

    async def append(self, nomination_event: AppendNominationEventCriteriaSchema):
        self.__criteria_manager.raise_exception_if_criteria_names_not_unique(
            nomination_event.criterias
        )
        await append_nomination_for_event_criteria_db(
            self.__db,
            self.__appender.nomination_db,
            self.__appender.event_db,
            self.__appender.user_db,
            self.__appender.judges_db,
            nomination_event,
        )
