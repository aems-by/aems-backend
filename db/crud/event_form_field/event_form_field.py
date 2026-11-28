from sqlalchemy.orm import Session

from db.models.event import Event
from db.models.event_form_field import EventFormField


def get_fields_by_event_db(db: Session, event_id: int) -> list[EventFormField]:
    return (
        db.query(EventFormField)
        .filter(EventFormField.event_id == event_id)
        .order_by(EventFormField.sort_order.asc(), EventFormField.id.asc())
        .all()
    )


def get_field_by_id_db(db: Session, field_id: int) -> EventFormField | None:
    return db.query(EventFormField).filter(EventFormField.id == field_id).first()


def create_field_db(db: Session, field: EventFormField) -> EventFormField:
    db.add(field)
    db.commit()
    db.refresh(field)
    return field


def delete_field_db(db: Session, field: EventFormField) -> None:
    db.delete(field)
    db.commit()


def update_field_db(db: Session, field: EventFormField) -> EventFormField:
    db.commit()
    db.refresh(field)
    return field


def get_event_by_id_db(db: Session, event_id: int) -> Event | None:
    return db.query(Event).filter(Event.id == event_id).first()


def get_system_fields_keys_db(db: Session, event_id: int) -> set[str]:
    return {
        field.key
        for field in db.query(EventFormField)
        .filter(
            EventFormField.event_id == event_id,
            EventFormField.is_system.is_(True),
        )
        .all()
    }
