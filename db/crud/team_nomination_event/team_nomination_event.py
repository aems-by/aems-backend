from typing import cast
from sqlalchemy import and_, not_
from sqlalchemy.orm import Session
from sqlalchemy.testing import in_
from db.models.event import Event
from db.models.nomination import Nomination
from db.models.nomination_event import NominationEvent
from db.models.team import Team
from db.models.team_participant import TeamParticipant
from db.models.team_participant_nomination_event import TeamParticipantNominationEvent
from db.schemas.nomination_event.nomination_event import NominationEventSchema


def get_nomination_event_teams_ids_db(
    db: Session, nomination_event_db: type(NominationEvent)
):
    team_participant_ids = [
        team_participant_id
        for (team_participant_id,) in db.query(
            TeamParticipantNominationEvent.team_participant_id
        )
        .filter(
            TeamParticipantNominationEvent.nomination_event_id == nomination_event_db.id
        )
        .all()
    ]
    teams_ids = [
        team_id
        for (team_id,) in db.query(TeamParticipant.team_id)
        .filter(TeamParticipant.id.in_(team_participant_ids))
        .all()
    ]
    return teams_ids


def get_nomination_event_teams_db(
    db: Session, nomination_event_db: type(NominationEvent)
):
    team_ids = set(get_nomination_event_teams_ids_db(db, nomination_event_db))
    teams_db = db.query(Team).filter(
        Team.id.in_(team_ids),
        not_(Team.name.ilike("%default_team%"))
    ).all()
    return teams_db


def get_nomination_event_team_by_name_db(
    db: Session, nomination_event_db: type(NominationEvent), team_name: str
):
    team_participant_ids = [tp.id for tp in nomination_event_db.team_participants]

    team = (
        db.query(Team)
        .join(TeamParticipant)
        .filter(
            and_(
                TeamParticipant.id.in_(team_participant_ids),
                Team.name == team_name
            )
        )
        .first()
    )
    return team
