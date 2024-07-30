from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from starlette.responses import Response

from db.schemas.nomination_event.criteria_nomination_event import CriteriaNominationEventSchema
from dependencies.dependencies import get_db, authorized_only
from routes.criteria.criteria_service import CriteriaService
from urls import URLs

criteria = APIRouter(prefix=URLs.criteria.value, tags=URLs.criteria_tags.value)


@criteria.get(URLs.criteria.value)
async def get_nomination_event_criterias(
        response: Response,
        nomination_event: CriteriaNominationEventSchema = Depends(),
        token: str = Depends(authorized_only),
        db: Session = Depends(get_db)
):
    service = CriteriaService(db)
    return service.get_nomination_event_criterias(response, token, nomination_event)


@criteria.get(URLs.criteria_results.value)
async def get_nomination_event_teams_criteria_results(
        response: Response,
        nomination_event: CriteriaNominationEventSchema = Depends(),
        token: str = Depends(authorized_only),
        db: Session = Depends(get_db)
):
    service = CriteriaService(db)
    return service.get_nomination_event_criteria_results(response, token, nomination_event)
