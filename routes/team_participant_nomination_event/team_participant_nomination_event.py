from typing import Annotated

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session
from starlette.responses import Response

from db.schemas.nomination_event.nomination_event import NominationEventSchema
from db.schemas.team_nomination_event.delete_team_participant_nomination_event import (
    DeleteTeamParticipantNominationEventSchema,
)
from db.schemas.team_nomination_event.update_team_participant_nomination_event import (
    UpdateTeamParticipantNominationEventSchema,
)
from db.schemas.team_participant.team_participant_get import TeamParticipantSchema
from db.schemas.team_participant_nomination_event.append_teams_participants_nomination_event import (
    TeamParticipantNominationEventAppendSchema,
)
from db.schemas.team_participant_nomination_event.team_participant_nomination_event import \
    TeamParticipantNominationEventGetSchema
from dependencies.dependencies import get_db, authorized_only
from routes.team_participant_nomination_event.team_participant_nomination_event_service import (
    TeamParticipantNominationEventService,
)
from urls import URLs

team_participant_nomination_event = APIRouter(
    prefix=URLs.team_participant_nomination_event_prefix.value,
    tags=URLs.team_participant_nomination_event_tags.value,
)


@team_participant_nomination_event.get(URLs.team_participant.value)
async def get_team_participant_nomination_event(
    response: Response,
    event_id: Annotated[int, Query()],
    nomination_id: Annotated[int, Query()],
    token: str = Depends(authorized_only),
    db: Session = Depends(get_db),
) -> list[TeamParticipantNominationEventGetSchema]:
    service = TeamParticipantNominationEventService(db)
    return service.get_team_participant_nomination_event(
        response, token, event_id, nomination_id
    )


@team_participant_nomination_event.post(URLs.team_participant.value)
async def append_team_participant_nomination_event(
    response: Response,
    team_participant_nomination_event_data: TeamParticipantNominationEventAppendSchema,
    token: str = Depends(authorized_only),
    db: Session = Depends(get_db),
) -> dict[str, str]:
    service = TeamParticipantNominationEventService(db)
    return service.append_team_participant_nomination_event(
        response, token, team_participant_nomination_event_data
    )


@team_participant_nomination_event.patch(URLs.team_participant.value)
async def update_team_participant_nomination_event(
    response: Response,
    team_participant_nomination_event_data: UpdateTeamParticipantNominationEventSchema,
    token: str = Depends(authorized_only),
    db: Session = Depends(get_db),
):
    service = TeamParticipantNominationEventService(db)
    return service.update_team_participant_nomination_event(
        response, token, team_participant_nomination_event_data
    )


@team_participant_nomination_event.delete(URLs.team_participant.value)
async def delete_team_participant_nomination_event(
    response: Response,
    team_participant: TeamParticipantSchema,
    nomination_event: NominationEventSchema,
    token: str = Depends(authorized_only),
    db: Session = Depends(get_db),
):
    service = TeamParticipantNominationEventService(db)
    return service.delete_team_participant_nomination_event(
        response, token, team_participant, nomination_event
    )
