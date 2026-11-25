from datetime import datetime

from sqlalchemy.orm import Session

from db.models.appeal import Appeal, AppealMessage
from db.models.event import Event
from db.models.nomination_event import NominationEvent
from db.models.nominatuin_event_judge import NominationEventJudge
from db.models.user import User


def create_appeal_db(
    db: Session,
    recipient: str,
    event_id: int | None,
    topic: str,
    full_name: str,
    phone: str | None,
    email: str,
    text: str,
    user_id: int | None = None,
) -> Appeal:
    appeal_db = Appeal(
        recipient=recipient,
        event_id=event_id,
        topic=topic,
        full_name=full_name,
        phone=phone or "",
        email=email,
        text=text,
        user_id=user_id,
        status=Appeal.STATUS_NEW,
        created_at=datetime.utcnow(),
    )
    db.add(appeal_db)
    db.commit()
    db.refresh(appeal_db)
    return appeal_db


def get_appeal_by_id_db(db: Session, appeal_id: int) -> Appeal | None:
    return db.query(Appeal).filter(Appeal.id == appeal_id).first()


def get_published_events_db(db: Session) -> list[Event]:
    return (
        db.query(Event)
        .filter(Event.published.is_(True))
        .order_by(Event.name.asc())
        .all()
    )


def get_event_by_id_db(db: Session, event_id: int) -> Event | None:
    return db.query(Event).filter(Event.id == event_id).first()


def get_user_event_ids_db(db: Session, user_id: int) -> set[int]:
    """id мероприятий, за которые отвечает пользователь: владелец или судья."""
    owned = {
        event_id
        for (event_id,) in db.query(Event.id).filter(Event.owner_id == user_id).all()
    }
    judged = {
        event_id
        for (event_id,) in db.query(NominationEvent.event_id)
        .join(
            NominationEventJudge,
            NominationEventJudge.nomination_event_id == NominationEvent.id,
        )
        .filter(NominationEventJudge.judge_id == user_id)
        .all()
    }
    return owned | judged


def get_visible_appeals_db(db: Session, user_id: int, role: str) -> list[Appeal]:
    """Обращения, доступные пользователю в разделе «Обращения».

    admin  -> обращения к администрации портала;
    judge  -> обращения к мероприятиям, где пользователь владелец или судья.
    """
    query = db.query(Appeal).order_by(Appeal.created_at.desc())

    if role == "admin":
        query = query.filter(Appeal.recipient == Appeal.RECIPIENT_ADMIN)
    elif role == "judge":
        event_ids = get_user_event_ids_db(db, user_id)
        if not event_ids:
            return []
        query = query.filter(
            Appeal.recipient == Appeal.RECIPIENT_EVENT,
            Appeal.event_id.in_(event_ids),
        )
    else:
        return []

    return query.all()


def has_access_to_appeal_db(db: Session, appeal: Appeal, user_id: int, role: str) -> bool:
    if appeal.recipient == Appeal.RECIPIENT_ADMIN:
        return role == "admin"
    return role == "judge" and appeal.event_id in get_user_event_ids_db(db, user_id)


def get_my_appeals_db(db: Session, user_id: int) -> list[Appeal]:
    """Обращения, созданные авторизованным пользователем.

    Основной признак — user_id; обращения, созданные до появления привязки,
    подхватываются по совпадению email.
    """
    user_email = db.query(User.email).filter(User.id == user_id).first()
    user_email = user_email[0] if user_email else None

    query = db.query(Appeal).filter(Appeal.user_id == user_id)
    if user_email:
        legacy = db.query(Appeal).filter(
            Appeal.user_id.is_(None), Appeal.email == user_email
        )
        query = query.union(legacy)
    return query.order_by(Appeal.created_at.desc()).all()


def has_my_access_to_appeal_db(db: Session, appeal: Appeal, user_id: int) -> bool:
    if appeal.user_id is not None:
        return appeal.user_id == user_id
    user_email = db.query(User.email).filter(User.id == user_id).first()
    return bool(user_email and user_email[0] and appeal.email == user_email[0])


def add_appeal_message_db(
    db: Session, appeal_id: int, sender_role: str, sender_name: str, text: str
) -> AppealMessage:
    message_db = AppealMessage(
        appeal_id=appeal_id,
        sender_role=sender_role,
        sender_name=sender_name,
        text=text,
        created_at=datetime.utcnow(),
    )
    db.add(message_db)
    return message_db


def set_appeal_status_db(db: Session, appeal: Appeal, status: str) -> None:
    appeal.status = status
    db.add(appeal)


def get_appeal_recipients_emails_db(db: Session, appeal: Appeal) -> list[str]:
    """Кому уходит уведомление о новом обращении.

    Обращение администрации -> общая почта поддержки;
    Обращение мероприятию -> владелец + судьи мероприятия.
    """
    if appeal.recipient != Appeal.RECIPIENT_EVENT or not appeal.event_id:
        return []

    owner_email = (
        db.query(User.email)
        .join(Event, Event.owner_id == User.id)
        .filter(Event.id == appeal.event_id)
        .first()
    )

    judges_emails = (
        db.query(User.email)
        .join(
            NominationEventJudge,
            NominationEventJudge.judge_id == User.id,
        )
        .join(
            NominationEvent,
            NominationEvent.id == NominationEventJudge.nomination_event_id,
        )
        .filter(NominationEvent.event_id == appeal.event_id)
        .all()
    )

    emails: list[str] = []
    if owner_email and owner_email[0]:
        emails.append(owner_email[0])
    for (email,) in judges_emails:
        if email:
            emails.append(email)

    # без дублей, порядок сохраняется
    return list(dict.fromkeys(emails))
