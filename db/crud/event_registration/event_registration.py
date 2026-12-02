from datetime import datetime

from sqlalchemy import func
from sqlalchemy.orm import Session

from db.models.event import Event
from db.models.event_registration import EventRegistration


def get_event_by_id_db(db: Session, event_id: int) -> Event | None:
    return db.query(Event).filter(Event.id == event_id).first()


def get_registration_db(
    db: Session, event_id: int, email: str
) -> EventRegistration | None:
    return (
        db.query(EventRegistration)
        .filter(
            EventRegistration.event_id == event_id,
            EventRegistration.email == email,
        )
        .first()
    )


def get_registration_by_email_ci_db(
    db: Session, event_id: int, email: str
) -> EventRegistration | None:
    """Поиск заявки по почте без учёта регистрация (для публичной проверки)."""
    return (
        db.query(EventRegistration)
        .filter(
            EventRegistration.event_id == event_id,
            func.lower(EventRegistration.email) == (email or "").strip().lower(),
        )
        .first()
    )


def count_registrations_db(db: Session, event_id: int) -> int:
    """Занятые места: новые и подтверждённые заявки (отклонённые и
    отменённые участником не считаем — место освобождается)."""
    return (
        db.query(func.count(EventRegistration.id))
        .filter(
            EventRegistration.event_id == event_id,
            EventRegistration.status.in_(
                [EventRegistration.STATUS_NEW, EventRegistration.STATUS_CONFIRMED]
            ),
        )
        .scalar()
        or 0
    )


def create_registration_db(
    db: Session,
    event_id: int,
    full_name: str,
    email: str,
    answers: str,
    status: str,
    personal_data_consent: bool = False,
    portal_rules_consent: bool = False,
) -> EventRegistration:
    registration_db = EventRegistration(
        event_id=event_id,
        full_name=full_name,
        email=email,
        answers=answers,
        status=status,
        personal_data_consent=personal_data_consent,
        portal_rules_consent=portal_rules_consent,
        created_at=datetime.utcnow(),
        updated_at=datetime.utcnow(),
    )
    db.add(registration_db)
    db.commit()
    db.refresh(registration_db)
    return registration_db


def get_registrations_by_event_db(
    db: Session, event_id: int, status: str | list[str] | None = None
) -> list[EventRegistration]:
    query = db.query(EventRegistration).filter(
        EventRegistration.event_id == event_id
    )
    if status:
        # строка → равенство, список → IN
        if isinstance(status, str):
            query = query.filter(EventRegistration.status == status)
        else:
            query = query.filter(EventRegistration.status.in_(status))
    return query.order_by(EventRegistration.created_at.desc()).all()


def get_registration_by_id_db(
    db: Session, registration_id: int
) -> EventRegistration | None:
    return (
        db.query(EventRegistration)
        .filter(EventRegistration.id == registration_id)
        .first()
    )


def set_registration_status_db(
    db: Session, registration_db: EventRegistration, status: str
) -> EventRegistration:
    registration_db.status = status
    registration_db.updated_at = datetime.utcnow()
    db.commit()
    db.refresh(registration_db)
    return registration_db


def delete_registration_db(db: Session, registration_db: EventRegistration) -> None:
    db.delete(registration_db)
    db.commit()
