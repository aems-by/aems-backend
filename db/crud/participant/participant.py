from typing import cast
from sqlalchemy import ColumnElement, desc, or_, and_, select
from pydantic import EmailStr
from sqlalchemy.ext.asyncio import AsyncSession

from db.models.event import Event
from db.models.match import Match
from db.models.nomination import Nomination
from db.models.nomination_event import NominationEvent
from db.models.participant import Participant
from db.models.team import Team
from db.models.team_participant import TeamParticipant
from db.models.team_participant_nomination_event import TeamParticipantNominationEvent
from db.schemas.participant.participant_create import ParticipantCreateSchema
from db.schemas.participant.participant_update import ParticipantUpdateSchema


async def create_participant_db(
    db: AsyncSession,
    participant: ParticipantCreateSchema,
    photo_path: str,
    creator_id: int,
) -> type(Participant):
    participant_db = Participant(**participant.model_dump())
    participant_db.creator_id = creator_id
    if photo_path:
        participant_db.photo_path = photo_path

    team_db = Team(
        name=f"default_team_{participant.email}", creator_id=participant_db.creator_id
    )
    participant_db.teams.append(team_db)
    db.add(participant_db)
    db.add(team_db)
    await db.commit()
    return participant_db


async def get_participant_by_email_db(
    db: AsyncSession, email: EmailStr
) -> type(Participant) | None:
    participant_db = await db.execute (
        select(Participant)
        .filter(cast("ColumnElement[bool]", Participant.email == email))
    )
    return participant_db.scalars().first()


async def get_participant_by_id_db(
    db: AsyncSession, participant_id: int
) -> type(Participant) | None:
    participant = await db.execute(
        select(Participant)
        .filter(cast("ColumnElement[bool]", Participant.id == participant_id))
    )
    return participant.scalars().first()


async def get_participants_by_owner_db(
    db: AsyncSession, offset: int, limit: int, owner_id: int
) -> list[type(Participant)] | None:
    participants_db = await (
        db.execute(select(Participant)
        .order_by(desc(cast("ColumnElement[int]", Participant.id)))
        .filter(cast("ColumnElement[bool]", Participant.creator_id == owner_id))
        .offset(offset)
        .limit(limit)
        )
    )
    return participants_db.scalars().all()


async def get_participant_by_name_db(
    db: AsyncSession, name: str, offset: int, limit: int, user_id: int = None
) -> list[type(Participant)] | None:
    name_filters = __create_name_filter(name)

    if user_id is not None:
        name_filters = and_(
            *name_filters,
            cast("ColumnElement[bool]", Participant.creator_id == user_id)
        )

    participants_db = await db.execute( 
        (select(Participant)
        .filter(*name_filters)
        .offset(offset)
        .limit(limit)
        )
    )
    return participants_db.scalars().all()


async def get_participant_by_name_and_team_id_db(
        db: AsyncSession, team_id: int, name: str | None, offset: int, limit: int, user_id: int = None
) -> list[type(Participant)] | None:
    filters = [Participant.teams.any(id=team_id)]  # Фильтр по команде

    if name:
        name_filters = __create_name_filter(name)
        filters.extend(name_filters)

    if user_id is not None:
        filters.append(cast("ColumnElement[bool]", Participant.creator_id == user_id))

    participants_db = await db.execute(
        select(Participant)
        .filter(*filters)
        .offset(offset)
        .limit(limit)
    )

    return participants_db.scalars().all()


async def get_participant_stats_db(db: AsyncSession, participant_id: int):
    result = await db.execute(
        select(
            Participant,
            Nomination.name.label("nomination_name"),
            Event.name.label("event_name"),
        )
        .select_from(Participant)
        .outerjoin(TeamParticipant)
        .outerjoin(TeamParticipantNominationEvent)
        .outerjoin(NominationEvent)
        .outerjoin(Nomination)
        .outerjoin(Event)
        .filter(Participant.id == participant_id)
    )
    participants_db = result.all()

    response = {}
    if participants_db:
        participant = participants_db[0][0]
        response = {
            "participant": {
                "id": participant.id,
                "email": participant.email,
                "first_name": participant.first_name,
                "second_name": participant.second_name,
                "third_name": participant.third_name,
                "region": participant.region,
                "birth_date": participant.birth_date,
                "is_verified": participant.is_verified,
            }
        }

        response.update(
            {
                "participation": [
                    {
                        "event_name": nomination_event.event_name,
                        "nomination_name": nomination_event.nomination_name,
                    }
                    for nomination_event in participants_db if nomination_event.event_name
                ]
            }
        )

    return response


def hide_participant_db(db: AsyncSession, participant_db: type(Participant)):
    participant_db.hidden = True
    db.add(participant_db)
    db.commit()


async def update_participant_db(
    db: AsyncSession,
    participant_db: type(Participant),
    participant_data: ParticipantUpdateSchema,
    photo_path: str,
):
    result = await db.execute(
        select((Team)
        .filter(
            cast(
                "ColumnElement[bool]",
                Team.name == f"default_team_{participant_db.email}",
                )
            )
        )
    )
    team_db = result.scalars().first()
    team_db.name = (
        f"default_team_{participant_data.email}"
        if participant_data.email is not None
        else team_db.name
    )

    for var, value in vars(participant_data).items():
        (
            setattr(participant_db, var, value)
            if value is not None
            else getattr(participant_db, var)
        )
    if photo_path:
        participant_db.photo_path = photo_path

    db.add(participant_db)
    db.add(team_db)
    await db.commit()


def __create_name_filter(name: str):
    names_parts = name.split()
    name_filters = []

    for part in names_parts:
        name_filters.append(
            or_(
                Participant.first_name.ilike(f"%{part}%"),
                Participant.second_name.ilike(f"%{part}%"),
                Participant.third_name.ilike(f"%{part}%")
            )
        )
    
    return name_filters


async def set_is_verified_db(
        db: AsyncSession,
        participant_db: Participant
        ):
    participant_db.is_verified = True
    await db.commit()


async def get_is_verified(
        db: AsyncSession,
        participant_id: int):
    participant = await get_participant_by_id_db(db, participant_id)
    
    return participant.is_verified


async def get_not_verified(
        db: AsyncSession,
):
    results = await db.execute(
        select(Participant)
        .filter(cast("ColumnElement[bool]", Participant.is_verified == False))
    )
    return results.scalars().all()
