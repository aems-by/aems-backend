from datetime import datetime

from fastapi import HTTPException, BackgroundTasks
from sqlalchemy.orm import Session
from starlette import status
from starlette.responses import FileResponse

from db.crud.criteria.criteria import get_nomination_event_criteria_results
from db.crud.nomination_event.nomination_event import (
    get_nomination_events_by_nomination_event_db,
)
from db.crud.race_round.race_round import get_race_rounds_full_info_db
from db.models.event import Event
from db.models.nomination import Nomination
from db.models.nomination_event import NominationEvent
from db.schemas.nomination_event.nomination_event_type import NominationEventType
from managers.criteria_manager import CriteriaManager

from managers.feedback_manager import FeedbackManager
from managers.file_manager import FileManager

import os


class Protocol:

    def __init__(self, db: Session, nomination: type(Nomination), event: type(Event)):
        self.__nomination = nomination
        self.__event = event
        self.file_folder = os.path.join("static", "files")

        self.__file_manager = FileManager()
        self.__feedback_manager = FeedbackManager()
        self.__db = db

        self.__final_protocol_name = "Итоговый протокол "
        self.__discvalification = "Дисквалификация"
        self.__stage_key = "stages"
        self.__final_score_key = "final_score"
        self.__team_key = "team_data"
        self.__column_header_key = "column"

        self.__teams_not_found_error = "teams not found"

        self.__criteria_manager = CriteriaManager(db)

    def get_protocol(self, background_tasks: BackgroundTasks):
        timestamp = datetime.now().strftime("%Y%m%d%H%M%S")

        file_name = self.__final_protocol_name + f"{timestamp}"

        file_path = os.path.join(self.file_folder, file_name)

        columns_num, html_data = self.__map_data()

        self.__file_manager.create_final_protocol(file_path, html_data, columns_num)
        self.__file_manager.delete_file(file_path, background_tasks)

        return FileResponse(file_path, filename=file_name, media_type="application/pdf")

    def __map_data(self):
        columns_num = 3  # 3 потому что колонки "Место", "Команда" и "Итоговый результат будут всегда

        nomination_event = get_nomination_events_by_nomination_event_db(
            self.__db, self.__event, self.__nomination
        )

        formatted_data = self.__format_data_from_type(nomination_event)
        columns_num += len(formatted_data[self.__column_header_key])

        date_obj = datetime.fromisoformat(self.__event.holding_finish_date.replace("Z", "+00:00"))
        formatted_date = date_obj.strftime("%d.%m.%Y")

        team_data = self.__feedback_manager.create_final_protocol(
            self.__nomination.name, self.__event.name, formatted_data, formatted_date, nomination_event.type
        )

        return columns_num, team_data

    def __format_data_from_type(self, nomination_event):
        nomination_event_type_info = {
            self.__column_header_key: [],
        }
        if nomination_event.type == NominationEventType.criteria:
            self.__format_criteria(nomination_event_type_info, nomination_event)

        elif nomination_event.type == NominationEventType.time:
            self.__format_race_round(nomination_event_type_info, nomination_event)

        elif nomination_event.type == NominationEventType.group:
            pass

        return nomination_event_type_info

    def __is_team_data_empty(self, team_data_db):
        return not team_data_db[self.__team_key]

    def __format_criteria(self, nomination_event_type_info, nomination_event):
        team_data_db = self.__criteria_manager.get_nomination_event_criteria_results(
            nomination_event
        )
        max_place = self.__criteria_manager.get_max_place(team_data_db)

        self.__raise_exception_if_not_found(team_data_db)

        criteria_names = (
            [criteria.criteria_name for criteria in team_data_db[self.__team_key][0]["criterias"]]
        )

        nomination_event_type_info[self.__column_header_key] = criteria_names
        nomination_event_type_info.update(team_data_db)

        for team_info in nomination_event_type_info[self.__team_key]:
            team_info[self.__stage_key] = team_info.pop("criterias")
            team_info[self.__final_score_key] = team_info.pop("total_score")

        nomination_event_type_info["max_place"] = max_place

    def __format_race_round(self, nomination_event_type_info, nomination_event):
        TIME_FORMAT = "%M:%S.%f"
        ZERO_TIME = datetime.strptime("0:0.0", TIME_FORMAT)

        team_data_db = get_race_rounds_full_info_db(
            self.__db, nomination_event
        )
        team_data_db = {"team_data": team_data_db}

        self.__raise_exception_if_not_found(team_data_db)

        attempt_names = (
            [f"Попытка {i + 1}" for i in range(len(team_data_db[self.__team_key][0]["attempts"]))]
        )

        nomination_event_type_info[self.__column_header_key] = attempt_names
        nomination_event_type_info.update({self.__team_key: []})

        for team_info in team_data_db[self.__team_key]:
            nomination_event_type_info[self.__team_key].append(team_info)
            
            team_info[self.__stage_key] = team_info.pop("attempts")
            for attempt in team_info[self.__stage_key]:
                if attempt["result"] is None or datetime.strptime(attempt["result"], "%M:%S.%f") == ZERO_TIME:
                    attempt["result"] = self.__discvalification

            team_info[self.__final_score_key] = (
                team_info["best_attempt"]["result"] if team_info["best_attempt"] else self.__discvalification
            )
            team_info.pop("best_attempt")

        nomination_event_type_info["max_place"] = 1

    def __raise_exception_if_not_found(self, team_data_db):
        if self.__is_team_data_empty(team_data_db):
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail={"error": self.__teams_not_found_error},
            )
