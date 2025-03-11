from typing import cast
from sqlalchemy import desc, select
from pydantic import EmailStr
from sqlalchemy import and_, not_
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import Session

from db.models.nomination_event import NominationEvent
from db.models.participant import Participant
from db.models.team import Team
from db.models.team_participant import TeamParticipant
from db.models.team_participant_nomination_event import TeamParticipantNominationEvent
from db.schemas.team.team import TeamSchema
from db.schemas.team.team_create import TeamCreateSchema
from db.schemas.team.team_update import TeamUpdateSchema


def create_team_db(
    db: Session,
    team: TeamCreateSchema,
    participants_db: list[Participant],
    creator_id: int,
):
    team_db = Team(name=team.name)
    team_db.creator_id = creator_id
    team_db.participants.extend(participants_db)
    db.add(team_db)
    db.commit()
    return team_db


def get_team_by_name_db(db: Session, team_name: str) -> type(Team) | None:
    team_db = (
        db.query(Team)
        .filter(cast("ColumnElement[bool]", Team.name == team_name))
        .first()
    )
    return team_db


async def get_team_by_id_db(db: AsyncSession, team_id: int) -> type(Team) | None:
    team_db = await db.execute(
        select(Team).filter(cast("ColumnElement[bool]", Team.id == team_id))
    )
    return team_db.scalars().first()


def get_team_participants_emails_db(db: Session, team_name: str) -> list[EmailStr]:
    team_db = get_team_by_name_db(db, team_name)
    participants_emails = [participant.email for participant in team_db.participants]
    return participants_emails


def get_teams_by_owner_db(
    db: Session, offset: int, limit: int, owner_id: int
) -> list[type(Team)]:
    teams_db = (
        db.query(Team)
        .order_by(desc(cast("ColumnElement[int]", Team.id)))
        .filter(
            and_(
                cast("ColumnElement[bool]", Team.creator_id == owner_id),
                cast("ColumnElement[bool]", not_(Team.name.ilike("%default_team%"))),
            )
        )
        .offset(offset)
        .limit(limit)
        .all()
    )
    return teams_db


def get_teams_db(db: Session, offset: int, limit: int) -> list[type(Team)]:
    teams_db = (
        db.query(Team)
        .filter(cast("ColumnElement[bool]", not_(Team.name.ilike("%default_team%"))))
        .offset(offset)
        .limit(limit)
        .all()
    )
    return teams_db


def update_team_db(db: Session, team_db: type(Team), team_data: TeamUpdateSchema):
    team_db.name = team_data.new_name
    db.add(team_db)
    db.commit()


def set_software_equipment_db(
    db, nomination_event_db: type(NominationEvent), software: str, equipment: str
):
    team_participant_nomination_events_db = db.query(
        TeamParticipantNominationEvent
    ).filter(
        and_(
            TeamParticipantNominationEvent.nomination_event_id
            == nomination_event_db.id,
            TeamParticipantNominationEvent.team_participant_id.in_(
                set(
                    team_participant.id
                    for team_participant in nomination_event_db.team_participants
                )
            ),
        )
    )

    for team_participant_nomination_event_db in team_participant_nomination_events_db:
        team_participant_nomination_event_db.software = software
        team_participant_nomination_event_db.equipment = equipment
        db.add(team_participant_nomination_event_db)


def team_check_existence_in_tournament_db(
    teams: list[TeamSchema], nomination_event_db: type(NominationEvent)
):
    received_teams_ids = set([team.id for team in teams])

    tournament_team_ids = set(
        team_participant.team_id
        for team_participant in nomination_event_db.team_participants
    )

    if received_teams_ids.issubset(tournament_team_ids):
        return True
    return False


def are_participants_in_nomination_event(db: Session, team_db: type(Team)):
    participants = db.query(TeamParticipant).filter(TeamParticipant.team_id == team_db.id).all()

    for participant in participants:
        is_in_event = db.query(TeamParticipantNominationEvent).filter(
            TeamParticipantNominationEvent.team_participant_id == participant.id
        ).first() is not None

        if is_in_event:
            return True

    return False


def delete_event_team_not_related_db(
    db: Session, team_db: type(Team)
):
    db.query(TeamParticipant).filter(TeamParticipant.team_id == team_db.id).delete()

    db.query(Team).filter(Team.id == team_db.id).delete()
    db.commit()

