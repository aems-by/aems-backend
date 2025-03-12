from typing import cast

from sqlalchemy import and_, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.ext.asyncio import AsyncSession
from db.models.event import Event
from db.models.event_organizer import EventOrganizer
from db.models.organizer import Organizer
from db.schemas.organizer.organizer_create import OrganizerCreateSchema
from db.schemas.organizer.organizer_update import OrganizerUpdateSchema


async def create_organizer_db(db: AsyncSession, organizer: OrganizerCreateSchema):
    organizer_db = Organizer(name=organizer.name)
    db.add(organizer_db)
    await db.commit()
    return organizer_db


def link_organizer_to_event_db(db: AsyncSession, event_id: int, organizer_id: int):
    link = EventOrganizer(event_id=event_id, organizer_id=organizer_id)
    db.add(link)
    db.commit()
    db.refresh(link)


async def check_existing_entry(db: AsyncSession, event_id: int, organizer_id: int) -> bool:
    existing_entry = (await db.execute(select(EventOrganizer).filter_by(
        event_id=event_id, organizer_id=organizer_id
    ))).scalars().first()
    return existing_entry is not None


def get_all_organizers_db(db: AsyncSession):
    return db.query(Organizer).all()


def get_organizers_db(
    db: AsyncSession, offset: int, limit: int
) -> list[type(Organizer)]:
    organizers_db = (
        db.query(Organizer)
        .offset(offset)
        .limit(limit)
        .all()
    )
    return organizers_db


def get_event_related_organizers(
    db: AsyncSession, event_db: Event
) -> list[type(Organizer)]:
    organizers_db = (
        db.query(Organizer)
        .filter(
            cast(
                "ColumnElement[bool]",
                Organizer.id.in_(
                    set([organizer_db.id for organizer_db in event_db.organizers])
                ),
            )
        )
        .all()
    )
    return organizers_db


def get_event_not_related_organizers(
    db: AsyncSession, event_db: Event, offset: int, limit: int
) -> list[type(Organizer)]:
    organizers_db = (
        db.query(Organizer)
        .filter(
            cast(
                "ColumnElement[bool]",
                Organizer.id.notin_(
                    set([organizer_db.id for organizer_db in event_db.organizers])
                ),
            )
        )
        .offset(offset)
        .limit(limit)
        .all()
    )
    return organizers_db


def get_event_related_organizers_starts_with(
    db: AsyncSession, event_db: Event, title: str
) -> list[type(Organizer)]:
    organizers_db = (
        db.query(Organizer)
        .filter(
            and_(
                Organizer.id.in_(
                    set([organizer_db.id for organizer_db in event_db.organizers])
                ),
                Organizer.name.ilike(f"%{title}%"),
            )
        )
        .all()
    )
    return organizers_db


def get_event_not_related_organizers_starts_with(
    db: AsyncSession, event_db: Event, title: str, offset: int, limit: int
) -> list[type(Organizer)]:
    organizers_db = (
        db.query(Organizer)
        .filter(
            and_(
                Organizer.id.notin_(
                    set([organizer_db.id for organizer_db in event_db.organizers])
                ),
                Organizer.name.ilike(f"%{title}%"),
            )
        )
        .offset(offset)
        .limit(limit)
        .all()
    )
    return organizers_db


def get_organizers_starts_with(
    db: AsyncSession, title: str, offset: int, limit: int
) -> list[type(Organizer)]:
    organizers_db = (
        db.query(Organizer)
        .filter(
            Organizer.name.ilike(f"%{title}%"),
        )
        .offset(offset)
        .limit(limit)
        .all()
    )
    return organizers_db


async def get_organizer_by_name_db(
    db: AsyncSession, name: str
) -> type(Organizer):
    result = await db.execute(
        select(Organizer)
        .filter(Organizer.name == name)
    )
    organizer_db = result.scalars().first()
    if result:
        await db.refresh(organizer_db)
    return organizer_db


def update_organizer_db(
    db: AsyncSession,
    organizer_db: type(Organizer),
    organizer_data: OrganizerUpdateSchema,
):
    organizer_db.name = organizer_data.new_name
    db.add(organizer_db)
    db.commit()


def get_organizer_by_id(db: AsyncSession, organizer_id: int) -> Organizer | None:
    organizer_db = db.query(Organizer).filter(Organizer.id == organizer_id).first()
    return organizer_db


def delete_organizer_db(db: AsyncSession, organizer_db: type(Organizer)):
    db.delete(organizer_db)
    db.commit()
