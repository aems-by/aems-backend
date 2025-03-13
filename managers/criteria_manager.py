from fastapi import HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from starlette import status

from db.crud.criteria.criteria import (
    get_nomination_event_criteria_results,
    get_criteria_by_id_db,
    set_criteria_result_db,
    get_team_criteria_db,
    check_all_criterias_set_db,
)
from db.models.criteria import Criteria
from db.models.criteria_team import CriteriaTeam
from db.models.nomination_event import NominationEvent
from db.models.team import Team
from db.schemas.criteria.criteria_create import CriteriaCreateSchema
from db.schemas.criteria.criteria_get import CriteriaGetSchema
from db.schemas.nomination_event.criteria_nomination_event import (
    CriteriaNominationEventSchema,
)


class CriteriaManager:

    __db: AsyncSession

    def __init__(self, db: AsyncSession):
        self.__db = db

        self.__criterias_names_not_unique_error = "criterias names has duplicates"
        self.__criteria_not_found_error = "criteria not found"
        self.__criteria_not_found_in__nomination_event_error = (
            "criteria not in nomination event"
        )
        self.__not_all_criterias_set_error = "not all criterias set"

    def get_nomination_event_criterias(
        self, nomination_event_db: type(NominationEvent)
    ):
        return [
            CriteriaGetSchema.from_orm(criteria_db)
            for criteria_db in nomination_event_db.criterias
        ]

    def raise_exception_if_criteria_names_not_unique(
        self, criterias: list[CriteriaCreateSchema]
    ):
        if len(set([criteria.name for criteria in criterias])) != len(criterias):
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail={"error": self.__criterias_names_not_unique_error},
            )

    async def get_nomination_event_criteria_results(
        self, nomination_event_db: CriteriaNominationEventSchema
    ):
        return await get_nomination_event_criteria_results(self.__db, nomination_event_db)

    async def get_by_id_or_raise_exception_if_not_found(self, criteria_id: int):
        criteria_db = await get_criteria_by_id_db(self.__db, criteria_id)
        self.raise_exception_if_criteria_not_found(criteria_db)
        return criteria_db

    async def set_criteria_result(self, team_criteria_db: type(CriteriaTeam), judge_id: int, score: int, criteria_stage_finished: bool):
        await set_criteria_result_db(self.__db, team_criteria_db, judge_id, score, criteria_stage_finished)

    async def get_team_criteria(self, team_db: type(Team), criteria_db: type(Criteria)):
        return await get_team_criteria_db(self.__db, team_db, criteria_db)

    def get_max_place(self, data):
        team_data = data["team_data"]
        if team_data:
            max_possible_score = sum(c.max_score for c in team_data[0]["criterias"])

            max_place = 4
            for team in team_data:
                percentage = round((team["total_score"] / max_possible_score) * 100)
                if percentage >= 70:
                    max_place = min(max_place, 1)
                    break
                elif percentage >= 51:
                    max_place = min(max_place, 2)
                elif percentage >= 40:
                    max_place = min(max_place, 3)

            return max_place

    def raise_exception_if_criteria_not_found(self, criteria_db: type(Criteria)):
        if criteria_db is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail={"error": self.__criteria_not_found_error},
            )

    def raise_exception_if_criteria_not_in_nomination_event(
        self, nomination_event_db: type(NominationEvent), criteria_db: type(Criteria)
    ):
        if criteria_db.id not in set(
            criteria_db.id for criteria_db in nomination_event_db.criterias
        ):
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail={"error": self.__criteria_not_found_in__nomination_event_error},
            )

    def raise_exception_if_score_wrong(self, criteria_db: type(Criteria), score: int):
        if score < 0 or criteria_db.max_score < score:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail={
                    "error": f"score should be larger or equal then 0 and less then or equal {criteria_db.max_score}"
                },
            )

    async def raise_exception_if_not_all_criterias_set(
        self, nomination_event_db: type(NominationEvent)
    ):
        all_criterias_set = await check_all_criterias_set_db(self.__db, nomination_event_db)
        if not all_criterias_set:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail={"error": self.__not_all_criterias_set_error},
            )
