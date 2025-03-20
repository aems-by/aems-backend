from typing import cast, List

from sqlalchemy import and_, delete, select
from sqlalchemy.orm import Session
from sqlalchemy import ColumnElement
from db.crud.event.event import get_event_by_id_db
from db.crud.nomination_event.nomination_event import get_nomination_event_db
from db.models.equipment import Equipment
from db.models.nomination import Nomination
from db.models.nomination_event import NominationEvent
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
from db.schemas.team_nomination_event.append_team_participant_nomination_event import (
    AppendTeamParticipantNominationEventSchema,
)
from db.schemas.team_nomination_event.update_team_participant_nomination_event import (
    UpdateTeamParticipantNominationEventSchema,
)
from db.schemas.team_participant_nomination_event.append_teams_participants_nomination_event import (
    TeamParticipantNominationEventAppendSchema,
)
from db.schemas.team_participant_nomination_event.team_participant_nomination_event import \
    TeamParticipantNominationEventGetSchema


def get_team_participant_nomination_event_db(
        db: Session, nomination_event_db: NominationEvent
) -> List[TeamParticipantNominationEventGetSchema]:
    query = (
        db.query(
            TeamParticipantNominationEvent,
            Equipment.equipment.label("equipment_label"),
            Software.software.label("software_label"),
        )
        .join(TeamParticipantNominationEvent.equipments, isouter=True)
        .join(TeamParticipantNominationEvent.softwares, isouter=True)
        .filter(TeamParticipantNominationEvent.nomination_event_id == nomination_event_db.id)
    )

    results = {}
    for row in query:
        event = row.TeamParticipantNominationEvent

        if event.id not in results:
            results[event.id] = TeamParticipantNominationEventGetSchema(
                id=event.id,
                team_participant_id=event.team_participant_id,
                nomination_event_id=event.nomination_event_id,
                supervisor_first_name=event.supervisor_first_name,
                supervisor_second_name=event.supervisor_second_name,
                supervisor_third_name=event.supervisor_third_name,
                educational_institution=event.educational_institution,
                additional_educational_institution=event.additional_educational_institution,
                softwares=[],
                equipments=[],
            )

        if row.software_label:
            results[event.id].softwares.append(row.software_label)
        if row.equipment_label:
            results[event.id].equipments.append(row.equipment_label)

    return list(results.values())


def get_team_participant_by_id_and_nomination_event_db(
    db: Session,
    nomination_event_db: type(NominationEvent),
    participant_db: type(Participant)
):
    participant_filter = (
        select(TeamParticipant.id)
        .filter(TeamParticipant.participant_id == participant_db.id)
    )

    return (
        db.query(TeamParticipantNominationEvent)
        .filter(
            and_(
                TeamParticipantNominationEvent.nomination_event_id == nomination_event_db.id,
                TeamParticipantNominationEvent.team_participant_id.in_(participant_filter)
            )
        )
        .first()
    )


def get_participants_in_nomination_event(
    db: Session,
    nomination_event_db: type(NominationEvent)
):
    team_participants = (
        db.query(Participant.id, TeamParticipantNominationEvent.educational_institution)
        .join(
            TeamParticipant,
            TeamParticipant.participant_id == Participant.id
        )
        .join(
            TeamParticipantNominationEvent,
            TeamParticipantNominationEvent.team_participant_id == TeamParticipant.id
        )
        .filter(TeamParticipantNominationEvent.nomination_event_id == nomination_event_db.id)
        .all()
    )
    return team_participants


def append_team_participant_nomination_event_db(
    db: Session,
    nomination_event_db: type(NominationEvent),
    participant_db: type(Participant),
    team_db: type(Team),
    team_participant_nomination_event: AppendTeamParticipantNominationEventSchema,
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
    nomination_event_db.team_participants.append(team_participant_db)
    db.add(nomination_event_db)
    db.commit()
    team_participant_nomination_event_db = (
        db.query(TeamParticipantNominationEvent)
        .filter(
            and_(
                TeamParticipantNominationEvent.team_participant_id
                == team_participant_db.id,
                TeamParticipantNominationEvent.nomination_event_id
                == nomination_event_db.id,
            )
        )
        .first()
    )
    team_participant_nomination_event_db.software = (
        team_participant_nomination_event.software
    )
    team_participant_nomination_event_db.equipment = (
        team_participant_nomination_event.equipment
    )
    db.add(nomination_event_db)
    db.commit()


def delete_team_participant_nomination_event_db(
    db: Session,
    nomination_event_db: type(NominationEvent),
    participant_db: type(Participant),
):
    team_participant_id = [
        team_participant_db.id
        for team_participant_db in nomination_event_db.team_participants
        if team_participant_db.participant_id == participant_db.id
    ][0]

    team_participant_nomination_event_db = (
        db.query(TeamParticipantNominationEvent)
        .filter(
            and_(
                TeamParticipantNominationEvent.nomination_event_id
                == nomination_event_db.id,
                TeamParticipantNominationEvent.team_participant_id
                == team_participant_id,
            )
        )
        .first()
    )

    db.query(TeamParticipantNominationEventSoftware).filter(
        TeamParticipantNominationEventSoftware.team_participant_nomination_event_id
        == team_participant_nomination_event_db.id
    ).delete()

    db.query(TeamParticipantNominationEventEquipment).filter(
        TeamParticipantNominationEventEquipment.team_participant_nomination_event_id
        == team_participant_nomination_event_db.id
    ).delete()

    db.query(TeamParticipantNominationEvent).filter(
        TeamParticipantNominationEvent.id == team_participant_nomination_event_db.id
    ).delete()

    db.commit()


def update_team_participant_nomination_event_db(
    db: Session,
    nomination_event_db: type(NominationEvent),
    team_participant_db: type(Participant),
    team_participant_nomination_event: UpdateTeamParticipantNominationEventSchema,
):
    team_participant_nomination_event_db = (
        db.query(TeamParticipantNominationEvent)
        .filter(
            and_(
                TeamParticipantNominationEvent.nomination_event_id
                == nomination_event_db.id,
                TeamParticipantNominationEvent.team_participant_id
                == team_participant_db.id,
            )
        )
        .first()
    )

    if team_participant_nomination_event.new_nomination_id is not None:
        new_nomination_db = db.query(Nomination).filter(
            Nomination.id == team_participant_nomination_event.new_nomination_id
        ).first()

        new_nomination_event_db = db.query(NominationEvent).filter(
            and_(
                NominationEvent.event_id == nomination_event_db.event_id,
                NominationEvent.nomination_id == new_nomination_db.id,
            )
        ).first()

        team_participant_nomination_event_db.nomination_event_id = new_nomination_event_db.id

    team_participant_nomination_event_db.supervisor_first_name = (
        team_participant_nomination_event.supervisor_first_name
        if team_participant_nomination_event.supervisor_first_name
        else team_participant_nomination_event_db.supervisor_first_name
    )
    team_participant_nomination_event_db.supervisor_second_name = (
        team_participant_nomination_event.supervisor_second_name
        if team_participant_nomination_event.supervisor_second_name
        else team_participant_nomination_event_db.supervisor_second_name
    )
    team_participant_nomination_event_db.supervisor_third_name = (
        team_participant_nomination_event.supervisor_third_name
        if team_participant_nomination_event.supervisor_third_name
        else team_participant_nomination_event_db.supervisor_third_name
    )

    team_participant_nomination_event_db.educational_institution = (
        team_participant_nomination_event.educational_institution
        if team_participant_nomination_event.educational_institution
        else team_participant_nomination_event_db.educational_institution
    )
    team_participant_nomination_event_db.additional_educational_institution = (
        team_participant_nomination_event.additional_educational_institution
        if team_participant_nomination_event.additional_educational_institution
        else team_participant_nomination_event_db.additional_educational_institution
    )

    db.add(team_participant_nomination_event_db)
    db.commit()


def refresh_db(
    db: Session,
    nomination_event_db: NominationEvent,
    team_participant_nomination_event: TeamParticipantNominationEventAppendSchema,
):
    team_db = (
        db.query(Team)
        .filter(
            cast(
                "ColumnElement[bool]",
                Team.id == team_participant_nomination_event.team_id,
            )
        )
        .first()
    )

    team_participants_to_delete = [
        team_participant_db.id
        for team_participant_db in db.query(TeamParticipant)
        .filter(TeamParticipant.team_id == team_db.id)
        .all()
    ]
    to_delete_team_participants_nomination_event_db = (
        db.query(TeamParticipantNominationEvent)
        .filter(
            and_(
                TeamParticipantNominationEvent.nomination_event_id
                == nomination_event_db.id,
                TeamParticipantNominationEvent.team_participant_id.in_(
                    team_participants_to_delete
                ),
            )
        )
        .all()
    )

    for tpne in to_delete_team_participants_nomination_event_db:
        tpne.softwares.clear()
        tpne.equipments.clear()
        db.add(tpne)
    db.commit()
    delete_tpne = delete(TeamParticipantNominationEvent).where(
        TeamParticipantNominationEvent.id.in_(
            tpne.id for tpne in to_delete_team_participants_nomination_event_db
        )
    )
    db.execute(delete_tpne)
    db.commit()

    __append_team_participant(
        db, nomination_event_db, team_participant_nomination_event
    )


def append_db(
    db: Session,
    nomination_event_db: NominationEvent,
    team_participant_nomination_event: TeamParticipantNominationEventAppendSchema,
):
    __append_team_participant(
        db, nomination_event_db, team_participant_nomination_event
    )


def __append_team_participant(
    db: Session,
    nomination_event_db: NominationEvent,
    team_participant_nomination_event: TeamParticipantNominationEventAppendSchema,
):
    team_participants_db = []

    for tp in team_participant_nomination_event.team_participants:

        team_participant_db = (
            db.query(TeamParticipant)
            .filter(
                and_(
                    TeamParticipant.team_id
                    == team_participant_nomination_event.team_id,
                    TeamParticipant.participant_id == tp.participant_id,
                )
            )
            .first()
        )
        team_participants_db.append(team_participant_db)

        team_participant_nomination_event_db = (
            db.query(TeamParticipantNominationEvent)
            .filter(
                and_(
                    TeamParticipantNominationEvent.team_participant_id
                    == team_participant_db.id,
                    TeamParticipantNominationEvent.nomination_event_id
                    == nomination_event_db.id,
                )
            )
            .first()
        )

        if team_participant_nomination_event_db is None:
            team_participant_nomination_event_db = TeamParticipantNominationEvent(
                team_participant_id=team_participant_db.id,
                nomination_event_id=nomination_event_db.id,
                softwares=[],
                equipments=[],
                educational_institution=tp.educational_institution,
                additional_educational_institution=tp.additional_educational_institution,
                supervisor_first_name=tp.supervisor_first_name,
                supervisor_second_name=tp.supervisor_second_name,
                supervisor_third_name=tp.supervisor_third_name,
            )
        else:
            await db.refresh(team_participant_nomination_event_db)

        team_participant_nomination_event_db.educational_institution = (
            tp.educational_institution
        )
        team_participant_nomination_event_db.additional_educational_institution = (
            tp.additional_educational_institution
        )

        team_participant_nomination_event_db.supervisor_first_name = (
            tp.supervisor_first_name
        )
        team_participant_nomination_event_db.supervisor_second_name = (
            tp.supervisor_second_name
        )
        team_participant_nomination_event_db.supervisor_third_name = (
            tp.supervisor_third_name
        )

        if tp.softwares is not None:
            for software in tp.softwares:
                software_db = Software(software=software.name)
                db.add(software_db)
                db.commit()
                team_participant_nomination_event_db.softwares.append(software_db)

        if tp.equipments is not None:
            db.add(team_participant_nomination_event_db)
            for equipment in tp.equipments:
                equipment_db = Equipment(equipment=equipment.name)
                db.add(equipment_db)
                db.commit()
                team_participant_nomination_event_db.equipments.append(equipment_db)

        db.add(team_participant_db)
        db.add(team_participant_nomination_event_db)
    db.commit()
