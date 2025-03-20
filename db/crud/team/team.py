from typing import cast
from sqlalchemy import desc, select, delete
from pydantic import EmailStr
from sqlalchemy import and_, not_
from sqlalchemy.ext.asyncio import AsyncSession

from db.models.nomination_event import NominationEvent
from db.models.participant import Participant
from db.models.team import Team
from db.models.team_participant import TeamParticipant
from db.models.team_participant_nomination_event import TeamParticipantNominationEvent
from db.schemas.team.team import TeamSchema
from db.schemas.team.team_create import TeamCreateSchema
from db.schemas.team.team_update import TeamUpdateSchema


async def create_team_db(
    db: AsyncSession,
    team: TeamCreateSchema,
    participants_db: list[Participant],
    creator_id: int,
):
    team_db = Team(name=team.name)
    team_db.creator_id = creator_id
    team_db.participants.extend(participants_db)
    db.add(team_db)
    await db.commit()
    await db.refresh(team_db)
    return team_db


async def get_team_by_name_db(db: AsyncSession, team_name: str) -> type(Team) | None:
    team_db = await db.execute(
        select(Team)
        .filter(cast("ColumnElement[bool]", Team.name == team_name))
    )
    return team_db.scalars().first()


async def get_team_by_id_db(db: AsyncSession, team_id: int) -> type(Team) | None:
    team_db = (await db.execute(
        select(Team).filter(cast("ColumnElement[bool]", Team.id == team_id))
    )).scalars().first()
    if team_db:
        await db.refresh(team_db)
    return team_db


async def get_team_participants_emails_db(db: AsyncSession, team_name: str) -> list[EmailStr]:
    team_db = await get_team_by_name_db(db, team_name)
    participants_emails = [participant.email for participant in team_db.participants]
    return participants_emails


async def get_teams_by_owner_db(
    db: AsyncSession, offset: int, limit: int, owner_id: int
):
    result = await db.execute(
        select(Team)
        .where(
            and_(
                Team.creator_id == owner_id,
                not_(Team.name.ilike("%default_team%")),
            )
        )
        .order_by(desc(Team.id))
        .offset(offset)
        .limit(limit)
    )
    return result.scalars().all()


async def get_teams_db(db: AsyncSession, offset: int, limit: int):
    result = await db.execute(
        select(Team)
        .where(not_(Team.name.ilike("%default_team%")))
        .offset(offset)
        .limit(limit)
    )
    return result.scalars().all()


async def update_team_db(db: AsyncSession, team_db: type(Team), team_data: TeamUpdateSchema):
    team_db.name = team_data.new_name
    db.add(team_db)
    await db.commit()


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


async def are_participants_in_nomination_event(db: AsyncSession, team_db: type(Team)) -> bool:
    result = await db.scalars(
        select(TeamParticipant).filter(TeamParticipant.team_id == team_db.id)
    )
    participants = result.all()

    for participant in participants:
        is_in_event = await db.scalar(
            select(TeamParticipantNominationEvent)
            .filter(TeamParticipantNominationEvent.team_participant_id == participant.id)
            .limit(1)
        )
        if is_in_event:
            return True

    return False


async def delete_event_team_not_related_db(
    db: AsyncSession, team_db: type(Team)
):
    await db.execute(delete(TeamParticipant).where(TeamParticipant.team_id == team_db.id))

    await db.execute(delete(Team).where(Team.id == team_db.id))
    await db.commit()

