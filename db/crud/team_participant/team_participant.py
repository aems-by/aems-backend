from sqlalchemy import and_, select
from sqlalchemy.orm import Session, load_only
from db.models.equipment import Equipment

from db.models.participant import Participant
from db.models.software import Software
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


def append_participants_to_team_db(
    db: Session, participants_dbs: set[type(Participant)], team_db: type(Team)
):
    for participant_db in participants_dbs:
        participant_db.teams.append(team_db)
    
    db.add_all(participants_dbs)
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


def delete_team_participants_list_from_all_event_nominations_db(
    db: Session, team_participants_ids: list[int]
):
    if not team_participants_ids:
        return

    team_participant_nomination_event_ids =  (
        db.scalars(
            db.query(TeamParticipantNominationEvent.id)
            .filter(
                TeamParticipantNominationEvent.team_participant_id.in_(team_participants_ids)
            )
        ).all()
    )
    
    delete_team_participants_software(db, team_participant_nomination_event_ids)
    delete_team_participants_equipment(db, team_participant_nomination_event_ids)

    (
        db.query(TeamParticipantNominationEvent)
        .filter(
            TeamParticipantNominationEvent.id.in_(team_participant_nomination_event_ids)
        ).delete()
    )
    db.commit()


def delete_team_participants_list_db(
    db: Session, team_participants_ids: list[int]
):
    if not team_participants_ids:
        return

    (
        db.query(TeamParticipant)
        .filter(TeamParticipant.id.in_(team_participants_ids))
        .delete()
    )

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


def delete_team_participants_software(
    db: Session, team_participant_nomination_event_ids: list[int]
):
    nomination_softwares_ids = (
        db.scalars(
            db.query(TeamParticipantNominationEventSoftware.software_id)
            .filter(
                TeamParticipantNominationEventSoftware.team_participant_nomination_event_id
                .in_(team_participant_nomination_event_ids)
            )
        ).all()
    )
    (
        db.query(TeamParticipantNominationEventSoftware)
        .filter(
            TeamParticipantNominationEventSoftware.software_id.in_(nomination_softwares_ids)
        ).delete()
    )
    (
        db.query(Software)
        .filter(
            Software.id.in_(nomination_softwares_ids)
        ).delete()
    )


def delete_team_participants_equipment(
    db: Session, team_participant_nomination_event_ids: list[int]
):
    nomination_equipment_ids = (
        db.scalars(
            db.query(TeamParticipantNominationEventEquipment.equipment_id)
            .filter(
                TeamParticipantNominationEventEquipment.team_participant_nomination_event_id
                .in_(team_participant_nomination_event_ids)
            )
        ).all()
    )
    (
        db.query(TeamParticipantNominationEventEquipment)
        .filter(
            TeamParticipantNominationEventEquipment.equipment_id.in_(nomination_equipment_ids)
        ).delete()
    )
    (
        db.query(Equipment)
        .filter(
            Equipment.id.in_(nomination_equipment_ids)
        ).delete()
    )
