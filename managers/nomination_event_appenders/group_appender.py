from sqlalchemy.orm import Session
from starlette.responses import Response

from db.schemas.nomination_event.append_nomination_event_group import (
    AppendNominationEventGroupSchema,
)
from managers.nomination_event_appenders.appender import NominationEventAppender


class GroupNominationEventAppender:
    def __init__(self, db: Session, appender: NominationEventAppender):
        self.__db = db
        self.__appender = appender

    def append(
        self,
        response: Response,
        token: str,
        nomination_event: AppendNominationEventGroupSchema,
    ):
        pass
