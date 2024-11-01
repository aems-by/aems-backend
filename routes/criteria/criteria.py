from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from starlette.responses import Response

from db.schemas.criteria.criteria_set_result import CriteriaSetResultSchema
from db.schemas.nomination_event.criteria_nomination_event import (
    CriteriaNominationEventSchema,
)
from dependencies.dependencies import get_db, authorized_only
from routes.criteria.criteria_service import CriteriaService
from urls import URLs

criteria = APIRouter(prefix=URLs.criteria.value, tags=URLs.criteria_tags.value)


@criteria.get(URLs.get_nomination_event_criterias.value)
async def get_nomination_event_criterias(
    response: Response,
    nomination_event: CriteriaNominationEventSchema = Depends(),
    token: str = Depends(authorized_only),
    db: Session = Depends(get_db),
):
    service = CriteriaService(db)
    return service.get_nomination_event_criterias(response, token, nomination_event)


@criteria.get(URLs.get_criteria_results.value)
async def get_nomination_event_teams_criteria_results(
    nomination_event: CriteriaNominationEventSchema = Depends(),
    db: Session = Depends(get_db),
):
    service = CriteriaService(db)
    return service.get_nomination_event_criteria_results(nomination_event)


@criteria.post(URLs.set_criteria_result.value)
async def set_nomination_event_teams_criteria_result(
    response: Response,
    nomination_event_criteria: CriteriaSetResultSchema,
    token: str = Depends(authorized_only),
    db: Session = Depends(get_db),
):
    service = CriteriaService(db)
    return service.set_nomination_event_teams_criteria_result(
        response, token, nomination_event_criteria
    )


@criteria.post(URLs.set_criteria_result_in_bulk.value)
async def set_nomination_event_teams_criteria_result_in_bulk(
    response: Response,
    nomination_event_criterias: list[CriteriaSetResultSchema],
    token: str = Depends(authorized_only),
    db: Session = Depends(get_db),
):
    service = CriteriaService(db)
    return service.set_nomination_event_teams_criteria_result_in_bulk(
        response, token, nomination_event_criterias
    )