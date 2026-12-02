from typing import cast
from sqlalchemy import ColumnElement, desc, or_, and_
from pydantic import EmailStr
from sqlalchemy.orm import Session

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


def create_participant_db(
    db: Session,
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
    db.commit()
    return participant_db


def get_participant_by_email_db(
    db: Session, email: EmailStr
) -> type(Participant) | None:
    participant_db = (
        db.query(Participant)
        .filter(cast("ColumnElement[bool]", Participant.email == email))
        .first()
    )
    return participant_db


def get_participant_by_id_db(
    db: Session, participant_id: int
) -> type(Participant) | None:
    participant = (
        db.query(Participant)
        .filter(cast("ColumnElement[bool]", Participant.id == participant_id))
        .first()
    )
    return participant


def get_participants_by_owner_db(
    db: Session, offset: int, limit: int, owner_id: int
) -> list[type(Participant)] | None:
    participants_db = (
        db.query(Participant)
        .order_by(desc(cast("ColumnElement[int]", Participant.id)))
        .filter(cast("ColumnElement[bool]", Participant.creator_id == owner_id))
        .offset(offset)
        .limit(limit)
        .all()
    )
    return participants_db


def get_participants_db(
    db: Session, offset: int, limit: int
) -> list[type(Participant)] | None:
    """Все участники системы (без фильтра по создателю).

    Используется администратором с адреса полного доступа: чужие
    участники видны только с этого адреса.
    """
    participants_db = (
        db.query(Participant)
        .order_by(desc(cast("ColumnElement[int]", Participant.id)))
        .offset(offset)
        .limit(limit)
        .all()
    )
    return participants_db


def get_participant_by_name_db(
    db: Session, name: str, offset: int, limit: int, user_id: int = None
) -> list[type(Participant)] | None:
    name_filters = __create_name_filter(name)

    if user_id is not None:
        name_filters = and_(
            *name_filters,
            cast("ColumnElement[bool]", Participant.creator_id == user_id)
        )

    participants_db = (
        db.query(Participant)
        .filter(*name_filters)
        .offset(offset)
        .limit(limit)
        .all()
    )
    return participants_db


def get_participant_by_name_and_team_id_db(
        db: Session, team_id: int, name: str | None, offset: int, limit: int, user_id: int = None
) -> list[type(Participant)] | None:
    filters = [Participant.teams.any(id=team_id)]  # Фильтр по команде

    if name:
        name_filters = __create_name_filter(name)
        filters.extend(name_filters)

    if user_id is not None:
        filters.append(cast("ColumnElement[bool]", Participant.creator_id == user_id))

    participants_db = (
        db.query(Participant)
        .filter(*filters)
        .offset(offset)
        .limit(limit)
        .all()
    )

    return participants_db


def get_participant_stats_db(db: Session, participant_id: int):
    participants_db = (
        db.query(
            Participant,
            Nomination.name.label("nomination_name"),
            Event.name.label("event_name"),
            Event.id.label("event_id"),
            Event.holding_start_date.label("event_start_date"),
            Event.holding_finish_date.label("event_end_date"),
        )
        .select_from(Participant)
        .outerjoin(TeamParticipant)
        .outerjoin(TeamParticipantNominationEvent)
        .outerjoin(NominationEvent)
        .outerjoin(Nomination)
        .outerjoin(Event)
        .filter(Participant.id == participant_id)
        .all()
    )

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
                "photo_path": participant.photo_path,
                # создатель записи: фронт показывает бейдж
                # «Создан другим пользователем» на чужой карточке
                "creator_id": participant.creator_id,
                # служебные бейджи-иконки (видны администратору
                # с адресом полного доступа)
                "badges": participant.badges or [],
            }
        }

        response.update(
            {
                "participation": [
                    {
                        "event_name": nomination_event.event_name,
                        "nomination_name": nomination_event.nomination_name,
                        # для ссылки на мероприятие и дат проведения
                        "event_id": nomination_event.event_id,
                        "event_start_date": nomination_event.event_start_date,
                        "event_end_date": nomination_event.event_end_date,
                    }
                    for nomination_event in participants_db if nomination_event.event_name
                ]
            }
        )

    return response


def hide_participant_db(db: Session, participant_db: type(Participant)):
    participant_db.hidden = True
    db.add(participant_db)
    db.commit()


def update_participant_db(
    db: Session,
    participant_db: type(Participant),
    participant_data: ParticipantUpdateSchema,
    photo_path: str,
):
    team_db = (
        db.query(Team)
        .filter(
            cast(
                "ColumnElement[bool]",
                Team.name == f"default_team_{participant_db.email}",
            )
        )
        .first()
    )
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
    db.commit()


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

def set_is_verified_db(
        db: Session,
        participant_db: Participant
        ):
    participant_db.is_verified = True
    db.commit()

def get_is_verified(
        db: Session,
        participant_id: int):
    participant = get_participant_by_id_db(db, participant_id)
    

    return participant.is_verified

def get_not_verified(
        db: Session,
):
    participants = (
        db.query(Participant)
        .filter(Participant.is_verified == False)
        .all()
    )
    return participants