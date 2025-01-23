from sqlalchemy import and_
from sqlalchemy.orm import Session

from db.models.participant import Participant
from db.models.team import Team
from db.models.team_participant import TeamParticipant
from db.models.team_participant_nomination_event import TeamParticipantNominationEvent
from db.models.team_participant_nomination_event_equipment import (
    TeamParticipantNominationEventEquipment,
)
from db.models.team_participant_nomination_event_software import (
    TeamParticipantNominationEventSoftware,
)
from db.schemas.participant.participant_get import ParticipantGetSchema


def get_team_participant_db(
    db: Session, team_db: type(Team), participant_db: type(Participant)
):
    team_participant_db = (
        db.query(TeamParticipant)
        .filter(
            and_(
                TeamParticipant.team_id == team_db.id,
                TeamParticipant.participant_id == participant_db.id,
            )
        )
        .first()
    )
    return team_participant_db


def get_emails_of_teams_participants_db(teams: list[type(Team)]) -> list[str]:
    participants_emails = []
    for team_db in teams:
        for participant in team_db.participants:
            participants_emails.append(participant.email)
    return participants_emails


def append_participant_to_team_db(
    db: Session, participant_db: type(Participant), team_db: type(Team)
):
    participant_db.teams.append(team_db)
    db.add(participant_db)
    db.commit()


def delete_participant_from_team_db(
    db: Session, participant_db: type(Participant), team_db: type(Team)
):
    participant_db.teams.remove(team_db)
    db.add(participant_db)
    db.commit()


def delete_team_participant_from_all_event_nominations_db(
    db: Session, team_participant_db: type(TeamParticipant)
):
    team_participant_nomination_event_db = (
        db.query(TeamParticipantNominationEvent)
        .filter(
            TeamParticipantNominationEvent.team_participant_id == team_participant_db.id
        )
        .all()
    )

    if team_participant_nomination_event_db:
        for nomination_event in team_participant_nomination_event_db:
            db.query(TeamParticipantNominationEventSoftware).filter(
                TeamParticipantNominationEventSoftware.team_participant_nomination_event_id
                == nomination_event.id
            ).delete()

            db.query(TeamParticipantNominationEventEquipment).filter(
                TeamParticipantNominationEventEquipment.team_participant_nomination_event_id
                == nomination_event.id
            ).delete()
            db.delete(nomination_event)

        db.commit()


def get_participants_by_relation_to_nomination_event_team_db(
    db: Session, nomination_event_db, team_db, related
):

    related_participant_ids = set(
        [
            team_participant_db.participant_id
            for team_participant_db in nomination_event_db.team_participants
            if team_participant_db.team_id == team_db.id
        ]
    )

    all_participants_ids = set(
        [
            team_participant_db.participant_id
            for team_participant_db in db.query(TeamParticipant)
            .filter(TeamParticipant.team_id == team_db.id)
            .all()
        ]
    )

    if related:
        participant_ids = related_participant_ids
    else:
        participant_ids = all_participants_ids - related_participant_ids

    participants_db = (
        db.query(Participant).filter(Participant.id.in_(participant_ids)).all()
    )
    return [
        ParticipantGetSchema.from_orm(participant_db)
        for participant_db in participants_db
    ]
