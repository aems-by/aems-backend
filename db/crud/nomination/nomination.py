from typing import cast

from sqlalchemy import and_, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import ColumnElement
from db.models.event import Event
from db.models.nomination import Nomination
from db.schemas.nomination.nomination_create import NominationCreateSchema
from db.schemas.nomination.nomination_update import NominationUpdateSchema


async def create_nomination_db(db: AsyncSession, user_id: int, nomination: NominationCreateSchema):
    nomination_db = Nomination(name=nomination.name, owner_id=user_id)
    db.add(nomination_db)
    await db.commit()
    await db.refresh(nomination_db)
    return nomination_db


def get_all_nominations_db(db: AsyncSession):
    return db.query(Nomination).all()


async def get_nominations_db(
    db: AsyncSession, user_id: int, offset: int, limit: int
) -> list[type(Nomination)]:
    nominations_db = await db.execute(
        select(Nomination)
        .filter(cast("ColumnElement[bool]", Nomination.owner_id == user_id))
        .offset(offset)
        .limit(limit)
    )
    return nominations_db.scalars().all()


async def get_event_related_nominations(
    db: AsyncSession, event_db: Event, offset: int, limit: int
) -> list[type(Nomination)]:
    nominations_db = await db.execute (
        select(Nomination)
        .filter(
            cast(
                "ColumnElement[bool]",
                Nomination.id.in_(
                    set([nomination_db.id for nomination_db in event_db.nominations])
                ),
            )
        )
        .offset(offset)
        .limit(limit)
    )
    return nominations_db.scalars().all()


async def get_event_not_related_nominations(
    db: AsyncSession, event_db: Event, offset: int, limit: int
) -> list[type(Nomination)]:
    nominations_db = await db.execute (
        select(Nomination)
        .filter(
            cast(
                "ColumnElement[bool]",
                Nomination.id.notin_(
                    set([nomination_db.id for nomination_db in event_db.nominations])
                ),
            )
        )
        .offset(offset)
        .limit(limit)
    )
    return nominations_db.scalars().all()

  
async def get_event_related_nominations_starts_with(
    db: AsyncSession, event_db: Event, title: str, offset: int, limit: int
) -> list[type(Nomination)]:
    nominations_db = await db.execute(
        select(Nomination)
        .filter(
            and_(
                Nomination.id.in_(
                    set([nomination_db.id for nomination_db in event_db.nominations])
                ),
                Nomination.name.ilike(f"%{title}%"),
            )
        )
        .offset(offset)
        .limit(limit)
    )
    return nominations_db.scalars().all()


async def get_event_not_related_nominations_starts_with(
    db: AsyncSession, event_db: Event, title: str, offset: int, limit: int
) -> list[type(Nomination)]:
    nominations_db = await db.execute(
        select(Nomination)
        .filter(
            and_(
                Nomination.id.notin_(
                    set([nomination_db.id for nomination_db in event_db.nominations])
                ),
                Nomination.name.ilike(f"%{title}%"),
            )
        )
        .offset(offset)
        .limit(limit)
    )
    return nominations_db.scalars().all()


async def get_nomination_by_name_and_user_id_db(
    db: AsyncSession, user_id: int, name: str
) -> type(Nomination):
    nomination_db = await db.execute(
        select(Nomination)
        .filter(and_(Nomination.name == name, Nomination.owner_id == user_id))
    )
    return nomination_db.scalars().first()


async def update_nomination_db(
    db: AsyncSession,
    nomination_db: type(Nomination),
    nomination_data: NominationUpdateSchema,
):
    nomination_db.name = nomination_data.new_name
    db.add(nomination_db)
    await db.commit()


def get_nomination_by_id_and_user_id_db(
    db: AsyncSession, user_id: int, nomination_id: int
) -> Nomination | None:
    nomination_db = (
        db.query(Nomination)
        .filter(and_(Nomination.id == nomination_id, Nomination.owner_id == user_id))
        .first()
    )
    return nomination_db


async def get_nomination_by_id(db: AsyncSession, nomination_id: int) -> Nomination | None:
    result = select(Nomination).filter(Nomination.id == nomination_id)
    nomination_db = (await db.execute(result)).scalars().first()
    if nomination_db:
        await db.refresh(nomination_db)
    return nomination_db

  
async def delete_nomination_db(db: AsyncSession, nomination_db: type(Nomination)):
    await db.delete(nomination_db)
    await db.commit()
