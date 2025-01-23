from typing import cast
from sqlalchemy import and_, not_
from sqlalchemy.orm import Session
from sqlalchemy.testing import in_
from db.models.event import Event
from db.models.nomination import Nomination
from db.models.nomination_event import NominationEvent
from db.models.participant import Participant
from db.models.team import Team
from db.models.team_participant import TeamParticipant
from db.models.team_participant_nomination_event import TeamParticipantNominationEvent
from db.models.team_participant_nomination_event_equipment import TeamParticipantNominationEventEquipment
from db.models.team_participant_nomination_event_software import TeamParticipantNominationEventSoftware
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


def delete_team_from_nomination_event_db(
    db: Session,
    nomination_event_db: type(NominationEvent),
    participants_db: list[type(Participant)],
):
    team_participant_ids = [
        team_participant_db.id
        for team_participant_db in nomination_event_db.team_participants
        if team_participant_db.participant_id in {participant.id for participant in participants_db}
    ]

    # Удаление связанных записей в TeamParticipantNominationEventSoftware
    db.query(TeamParticipantNominationEventSoftware).filter(
        TeamParticipantNominationEventSoftware.team_participant_nomination_event_id.in_(
            db.query(TeamParticipantNominationEvent.id).filter(
                TeamParticipantNominationEvent.nomination_event_id == nomination_event_db.id,
                TeamParticipantNominationEvent.team_participant_id.in_(team_participant_ids),
            )
        )
    ).delete(synchronize_session=False)

    # Удаление связанных записей в TeamParticipantNominationEventEquipment
    db.query(TeamParticipantNominationEventEquipment).filter(
        TeamParticipantNominationEventEquipment.team_participant_nomination_event_id.in_(
            db.query(TeamParticipantNominationEvent.id).filter(
                TeamParticipantNominationEvent.nomination_event_id == nomination_event_db.id,
                TeamParticipantNominationEvent.team_participant_id.in_(team_participant_ids),
            )
        )
    ).delete(synchronize_session=False)

    # Удаление записей в TeamParticipantNominationEvent
    db.query(TeamParticipantNominationEvent).filter(
        TeamParticipantNominationEvent.nomination_event_id == nomination_event_db.id,
        TeamParticipantNominationEvent.team_participant_id.in_(team_participant_ids),
    ).delete(synchronize_session=False)

    db.commit()

