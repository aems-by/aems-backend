from sqlalchemy.orm import Session
from starlette.responses import FileResponse

from db.crud.criteria.criteria import get_nomination_event_criteria_results
from db.crud.nomination_event.nomination_event import get_nomination_events_by_nomination_event_db
from db.models.event import Event
from db.models.nomination import Nomination
from db.models.nomination_event import NominationEvent
from db.schemas.nomination_event.nomination_event_type import NominationEventType

from managers.feedback_manager import FeedbackManager
from managers.file_manager import FileManager

import os


class Protocol:

    def __init__(self, db: Session, nomination: type(Nomination), event: type(Event)):
        self.__nomination = nomination
        self.__event = event
        self.file_folder = r"static\files"

        self.__file_manager = FileManager()
        self.__feedback_manager = FeedbackManager()
        self.__db = db

        self.__final_protocol_name = r"\Финальный протокол "

    def get_protocol(self):
        file_name = self.__final_protocol_name + f"{self.__event.name} - {self.__nomination.name}"
        file_path = self.file_folder + file_name

        if not os.path.isfile(file_path):
            columns_num, html_data = self.__map_data()
            self.__file_manager.create_final_protocol(file_path, html_data, columns_num)

        return FileResponse(file_path, filename=file_name, media_type="application/pdf")

    def __map_data(self) -> tuple[int, str]:
        columns_num = 3     # 3 потому что колонки "Место", "Команда" и "Итоговый результат будут всегда
        team_data = {}

        nomination_event = get_nomination_events_by_nomination_event_db(
            self.__db, self.__event, self.__nomination
        )

        if nomination_event.type == NominationEventType.criteria:
            team_data_db = get_nomination_event_criteria_results(
                self.__db, nomination_event
            )

            columns_num += len(team_data_db["team_data"][0]["criterias"])

            team_data = self.__feedback_manager.create_final_protocol(
                self.__nomination.name, self.__event.name, nomination_event, team_data_db
            )

        # оставила на время после презентации (елисей сказал сначала критерию доделать)
        if nomination_event.type == NominationEventType.time:
            pass

        if nomination_event.type == NominationEventType.group:
            pass

        return columns_num, team_data
