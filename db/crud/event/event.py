from typing import cast

from sqlalchemy.orm import Session
from sqlalchemy import ColumnElement
from db.models.event import Event
from db.schemas.event.event_by_id import EventWithNominationsSchema
from db.schemas.event.event_create import EventCreateSchema
from db.schemas.event.event_get import EventGetSchema
from db.schemas.event.event_list import EventListSchema
from db.schemas.event.event_update import EventUpdateSchema


def get_events_with_nominations_db(
    db: Session, offset: int, limit: int
) -> list[EventWithNominationsSchema]:
    events_db = db.query(Event).offset(offset).limit(limit).all()
    return get_events_with_nominations(events_db)


def get_events_with_nominations(
    events_db: list[type(Event)],
) -> list[EventWithNominationsSchema]:
    result = []
    for event_db in events_db:
        educational_institution = event_db.owner.educational_institution
        event_schema = EventGetSchema.from_orm(event_db)
        event_schema.educational_institution = educational_institution
        result.append(
            EventWithNominationsSchema(
                event=event_schema,
                nominations=[nomination_db for nomination_db in event_db.nominations],
            )
        )
    return result


def get_event_by_name_db(db: Session, name: str) -> type(Event) | None:
    event_db = (
        db.query(Event).filter(cast("ColumnElement[bool]", Event.name == name)).first()
    )
    return event_db


def get_event_by_id_db(db: Session, event_id: int) -> type(Event) | None:
    event_db = (
        db.query(Event)
        .filter(cast("ColumnElement[bool]", Event.id == event_id))
        .first()
    )
    return event_db


def get_all_events_by_owner_db(db: Session, owner_id: int) -> list[type(Event)]:
    events_db = (
        db.query(Event)
        .filter(cast("ColumnElement[bool]", Event.owner_id == owner_id))
        .all()
    )
    return events_db


def create_event_db(
    db: Session, event: EventCreateSchema, logo_path: str, rule_path: str, owner_id: int
):
    event_db = Event(
        **event.model_dump(),
        logo_path=logo_path,
        event_rules=rule_path,
        owner_id=owner_id
    )
    db.add(event_db)
    db.commit()


def update_event_db(
    db: Session, event_db: type(Event), event_data: EventUpdateSchema
) -> type(Event):
    for var, value in vars(event_data).items():
        setattr(event_db, var, value) if value else getattr(event_db, var)
    db.add(event_db)
    db.commit()


def update_logo_db(db: Session, event_db: type(Event), logo_path: str):
    event_db.logo_path = logo_path
    db.add(event_db)
    db.commit()


def update_rules_db(db: Session, event_db: type(Event), rules_path: str):
    event_db.event_rules = rules_path
    db.add(event_db)
    db.commit()
