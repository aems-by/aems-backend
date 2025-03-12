from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import Session

from db.models.nomination_event import NominationEvent
from db.models.participant import Participant
from db.models.team import Team


async def get_participants_of_nomination_event_db(
    db: AsyncSession, nomination_event_db: type(NominationEvent)
):
    participants_ids = set(
        participant_db.participant_id
        for participant_db in nomination_event_db.team_participants
    )
    participants_db = await db.execute(select(Participant).filter(Participant.id.in_(participants_ids)))
    return participants_db.scalars().all()


async def get_participants_of_nomination_event_exclude_team_db(
    db: AsyncSession, team_db: Team, nomination_event_db: type(NominationEvent)
):
    participants_ids = set(
        team_participant_db.participant_id
        for team_participant_db in nomination_event_db.team_participants
        if team_participant_db.team_id != team_db.id
    )
    participants_db = await db.execute(select(Participant).filter(Participant.id.in_(participants_ids)))
    return participants_db.scalars().all()


async def get_participants_of_nomination_event_by_team_db(
    db: AsyncSession, team_db: Team, nomination_event_db: type(NominationEvent)
):
    participants_ids = set(
        team_participant_db.participant_id
        for team_participant_db in nomination_event_db.team_participants
        if team_participant_db.team_id == team_db.id
    )
    participants_db = await db.execute(select(Participant).filter(Participant.id.in_(participants_ids)))
    return participants_db.scalars()
