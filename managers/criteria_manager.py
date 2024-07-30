from fastapi import HTTPException
from sqlalchemy.orm import Session
from starlette import status

from db.crud.criteria.criteria import get_nomination_event_criteria_results
from db.models.nomination_event import NominationEvent
from db.schemas.criteria.criteria_create import CriteriaCreateSchema
from db.schemas.criteria.criteria_get import CriteriaGetSchema
from db.schemas.nomination_event.criteria_nomination_event import CriteriaNominationEventSchema


class CriteriaManager:

    __db: Session

    def __init__(self, db: Session):
        self.__db = db

        self.__criterias_names_not_unique_error = "criterias names has duplicates"

    def get_nomination_event_criterias(self, nomination_event_db: type(NominationEvent)):
        return [CriteriaGetSchema.from_orm(criteria_db) for criteria_db in nomination_event_db.criterias]

    def raise_exception_if_criteria_names_not_unique(self, criterias: list[CriteriaCreateSchema]):
        if len(set([criteria.name for criteria in criterias])) != len(criterias):
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail={"error": self.__criterias_names_not_unique_error}
            )

    def get_nomination_event_criteria_results(self, nomination_event_db: CriteriaNominationEventSchema):
        return get_nomination_event_criteria_results(self.__db, nomination_event_db)
