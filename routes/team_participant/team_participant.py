from typing import Annotated

from fastapi import APIRouter, Depends, Body, Query
from sqlalchemy.orm import Session
from starlette.responses import Response

from db.schemas.team_participant.team_participant_append import (
    TeamParticipantAppendSchema,
)
from dependencies.dependencies import authorized_only, get_db
from routes.team_participant.team_participant_service import TeamParticipantService
from urls import URLs

team_participant = APIRouter(
    prefix=URLs.team_participant_prefix.value, tags=URLs.team_participant_tags.value
)


@team_participant.post(URLs.team_participant.value)
async def append_participant_to_team(
    response: Response,
    participants_ids: Annotated[list[int], Body()],
    team_id: Annotated[int, Body()],
    token: str = Depends(authorized_only),
    db: Session = Depends(get_db),
):
    service = TeamParticipantService(db)
    return service.append_participant_to_team(response, token, participants_ids, team_id)


@team_participant.get(URLs.participants_by_relation_to_nomination_event_team.value)
async def participants_by_relation_to_nomination_event_team(
    response: Response,
    event_id: Annotated[int, Query()],
    nomination_id: Annotated[int, Query()],
    team_id: Annotated[int, Query()],
    related: Annotated[bool, Query()],
    token: str = Depends(authorized_only),
    db: Session = Depends(get_db),
):
    service = TeamParticipantService(db)
    return service.get_participants_by_relation_to_nomination_event_team(
        response, token, event_id, nomination_id, team_id, related
    )


@team_participant.delete(URLs.delete_team_participant.value)
async def delete_team_participant(
    response: Response,
    team_id: Annotated[int, Query()],
    participants_ids: Annotated[list[int], Query()],
    token: str = Depends(authorized_only),
    db: Session = Depends(get_db),
):
    service = TeamParticipantService(db)
    return service.delete_team_participant(response, token, team_id, participants_ids)