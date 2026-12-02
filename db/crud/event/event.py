from typing import cast


from sqlalchemy.orm import Session
from sqlalchemy import and_, or_, not_, true, false, desc, exists


from db.crud.nomination_event.nomination_event import (
    teams_participants_by_nomination_event_id_db,
)
from db.models.event import Event
from db.models.event_organizer import EventOrganizer
from db.models.nomination import Nomination
from db.models.nomination_event import NominationEvent
from db.models.nominatuin_event_judge import NominationEventJudge
from db.models.organizer import Organizer
from db.models.participant import Participant
from db.models.team import Team
from db.models.team_participant import TeamParticipant
from db.models.team_participant_nomination_event import TeamParticipantNominationEvent
from db.models.user import User
from db.schemas.event.event_by_id import EventWithNominationsSchema
from db.schemas.event.event_create import EventCreateSchema
from db.schemas.event.event_get import EventGetSchema
from db.schemas.event.event_list import EventListSchema
from db.schemas.event.event_update import EventUpdateSchema
from db.schemas.event.event_with_nominations_and_team_participants import (
    EventWithNominationsAndTeamParticipants,
)
from db.schemas.nomination.nomination_get import NominationGetSchema
from db.schemas.nomination.nomination_with_team_participants import (
    NominationWithTeamParticipants,
)
from db.schemas.organizer.organizer_get import OrganizerGetSchema
from db.schemas.participant.participant_get import ParticipantGetSchema
from db.schemas.team_participant.team_participant import TeamParticipantsSchema


def get_events_with_nominations_db(
    db: Session,
    published: bool | None,
    event_name_chars: str | None,
    levels: list[str],
    offset: int,
    limit: int,
) -> list[EventWithNominationsSchema]:
    events_db = db.query(Event)

    if published is not None:
        events_db = events_db.filter(
            cast(
                "ColumnElement[bool]",
                Event.published == (true() if published is True else false()),
            )
        )

    if event_name_chars is not None:
        events_db = events_db.filter(Event.name.ilike(f"%{event_name_chars}%"))

    if len(levels) != 0:
        events_db = events_db.filter(Event.event_level.in_(levels))

    events_db = (
        events_db.order_by(desc(cast("ColumnElement[int]", Event.id)))
        .offset(offset)
        .limit(limit)
        .all()
    )
    return get_events_with_nominations(
        db,
        events_db,
    )


def get_events_with_nominations_by_judge_in_command_db(
    db: Session,
    user_id: int,
    published: bool,
    event_name_chars: str | None,
    levels: list[str],
    offset: int,
    limit: int,
):
    events_db = db.query(Event)
    if published is not None:
        events_db = events_db.filter(
            cast(
                "ColumnElement[bool]",
                Event.published == (true() if published is True else false()),
            )
        )

    if event_name_chars is not None:
        events_db = events_db.filter(Event.name.ilike(f"%{event_name_chars}%"))

    nomination_events_db = get_nomination_events_db_where_user_is_in_judge_command(
        db, user_id
    )
    events_ids = [
        nomination_event_db.event_id for nomination_event_db in nomination_events_db
    ]
    events_db = events_db.filter(
        and_(Event.id.in_(events_ids), Event.owner_id != user_id)
    )

    if len(levels) != 0:
        events_db = events_db.filter(Event.event_level.in_(levels))

    events_db = (
        events_db.order_by(desc(cast("ColumnElement[int]", Event.id)))
        .offset(offset)
        .limit(limit)
        .all()
    )

    nomination_ids = get_nomination_ids_where_user_is_in_judge_command(
        nomination_events_db
    )
    return get_events_with_nominations_by_judge_command(db, events_db, nomination_ids)


def get_events_with_nominations_by_judge_command(
    db: Session, events_db: list[type(Event)], nomination_ids
) -> list[EventWithNominationsSchema]:
    result = []
    events_ids = [event_db.id for event_db in events_db]
    event_id_nomination_id_to_nomination_event_db = {
        (
            nomination_event_db.event_id,
            nomination_event_db.nomination_id,
        ): nomination_event_db
        for nomination_event_db in db.query(NominationEvent)
        .filter(NominationEvent.event_id.in_(events_ids))
        .all()
    }
    for event_db in events_db:
        educational_institution = event_db.owner.educational_institution
        event_schema = EventGetSchema.from_orm(event_db)
        event_schema.educational_institution = educational_institution
        nominations = []
        for nomination_db in event_db.nominations:
            if nomination_db.id not in nomination_ids:
                continue
            nominations.append(
                NominationGetSchema(
                    id=nomination_db.id,
                    name=nomination_db.name,
                    reglament=event_id_nomination_id_to_nomination_event_db[
                        (event_db.id, nomination_db.id)
                    ].reglament,
                    participant_count=len(
                        event_id_nomination_id_to_nomination_event_db[
                            (event_db.id, nomination_db.id)
                        ].team_participants
                    ),
                    kind=event_id_nomination_id_to_nomination_event_db[
                        (event_db.id, nomination_db.id)
                    ].type,
                )
            )

        organizers = [OrganizerGetSchema.from_orm(organizer_db) for organizer_db in event_db.organizers]

        result.append(
            EventWithNominationsSchema(event=event_schema, nominations=nominations, organizers=organizers)
        )

    return result


def get_events_with_nominations_by_owner_db(
    db: Session,
    is_owner: bool | None,
    user_id: int,
    published: bool | None,
    event_name_chars: str | None,
    levels: list[str],
    offset: int,
    limit: int,
) -> list[EventWithNominationsSchema]:
    events_db = db.query(Event)

    if is_owner is not None:
        events_db = events_db.filter(
            cast(
                "ColumnElement[bool]",
                (
                    Event.owner_id == user_id
                    if is_owner is True
                    else Event.owner_id != user_id
                ),
            )
        )

    if published is not None:
        events_db = events_db.filter(
            cast(
                "ColumnElement[bool]",
                Event.published == (true() if published is True else false()),
            )
        )

    if event_name_chars is not None:
        events_db = events_db.filter(Event.name.ilike(f"%{event_name_chars}%"))

    if len(levels) != 0:
        events_db = events_db.filter(Event.event_level.in_(levels))

    events_db = (
        events_db.order_by(desc(cast("ColumnElement[int]", Event.id)))
        .offset(offset)
        .limit(limit)
        .all()
    )

    return get_events_with_nominations(db, events_db)


def get_events_with_nominations(
    db: Session,
    events_db: list[type(Event)],
) -> list[EventWithNominationsSchema]:

    result = []
    events_ids = [event_db.id for event_db in events_db]
    event_id_nomination_id_to_nomination_event_db = {
        (
            nomination_event_db.event_id,
            nomination_event_db.nomination_id,
        ): nomination_event_db
        for nomination_event_db in db.query(NominationEvent)
        .filter(NominationEvent.event_id.in_(events_ids))
        .all()
    }
    for event_db in events_db:
        educational_institution = event_db.owner.educational_institution
        event_schema = EventGetSchema.from_orm(event_db)
        event_schema.educational_institution = educational_institution
        nominations = []
        for nomination_db in event_db.nominations:
            nominations.append(
                NominationGetSchema(
                    id=nomination_db.id,
                    name=nomination_db.name,
                    reglament=event_id_nomination_id_to_nomination_event_db[
                        (event_db.id, nomination_db.id)
                    ].reglament,
                    participant_count=len(
                        event_id_nomination_id_to_nomination_event_db[
                            (event_db.id, nomination_db.id)
                        ].team_participants
                    ),
                    kind=event_id_nomination_id_to_nomination_event_db[
                        (event_db.id, nomination_db.id)
                    ].type,
                )
            )

        organizers = [OrganizerGetSchema.from_orm(organizer_db) for organizer_db in event_db.organizers]

        result.append(
            EventWithNominationsSchema(event=event_schema, nominations=nominations, organizers=organizers)
        )

    return result



def get_events_judged_nominations_db(
    db: Session, event_db: Event, user_id: int, foreign_access: bool = False
) -> list:
    query = db.query(NominationEvent, Nomination).join(
        Nomination, Nomination.id == NominationEvent.nomination_id
    )
    if foreign_access:
        # администратор с адреса полного доступа — все номинации
        # чужого мероприятия
        query = query.filter(NominationEvent.event_id == event_db.id)
    else:
        query = query.filter(
            NominationEvent.event_id == event_db.id,
            or_(
                NominationEvent.judges.any(User.id == user_id),
                event_db.owner_id == user_id,
            ),
        )
    return query.all()


def check_if_user_judge_in_event_db(db: Session, event_id: int, user_id: int):
    return (
        db.query(
            exists().where(
                NominationEvent.event_id == event_id,
                NominationEvent.judges.any(User.id == user_id),
            )
        )
    ).scalar()


def get_nomination_events_db_where_user_is_in_judge_command(db: Session, user_id: int):
    nomination_events_judge_db = (
        db.query(NominationEventJudge)
        .filter(cast("ColumnElement[bool]", NominationEventJudge.judge_id == user_id))
        .all()
    )
    nomination_events_ids = set()
    for nomination_event_judge_db in nomination_events_judge_db:
        nomination_events_ids.add(nomination_event_judge_db.nomination_event_id)
    nomination_events_db = (
        db.query(NominationEvent)
        .filter(NominationEvent.id.in_(nomination_events_ids))
        .all()
    )
    return nomination_events_db


def get_nomination_ids_where_user_is_in_judge_command(
    nomination_events_db: list[type(NominationEvent)],
):
    nomination_ids = set(
        nomination_event_db.nomination_id
        for nomination_event_db in nomination_events_db
    )
    return nomination_ids


def get_nomination_events_where_is_not_owner_and_in_judge_command(
    db: Session,
    user_id: int,
    nomination_events_db: list[type(NominationEvent)],
    offset: int,
    limit: int,
):
    events_ids = set(
        nomination_event_db.event_id for nomination_event_db in nomination_events_db
    )
    events_db = (
        db.query(Event)
        .filter(and_(Event.id.in_(events_ids), Event.owner_id != user_id))
        .offset(offset)
        .limit(limit)
        .all()
    )
    return events_db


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


def get_published_registration_events_db(
    db: Session,
) -> list[type(Event)]:
    """Опубликованные мероприятия (только регистрация) — для публичной
    страницы «Проверка регистрации»."""
    return (
        db.query(Event)
        .filter(Event.event_type == "registration", Event.published.is_(True))
        .order_by(Event.holding_start_date)
        .all()
    )


def get_event_by_id_with_nominations_db(db: Session, event_db: type(Event)):
    educational_institution = event_db.owner.educational_institution
    event_schema = EventGetSchema.from_orm(event_db)
    event_schema.educational_institution = educational_institution

    nominations_ids = [nomination_db.id for nomination_db in event_db.nominations]

    nomination_events_db = (
        db.query(NominationEvent)
        .filter(
            and_(
                NominationEvent.event_id == event_db.id,
                NominationEvent.nomination_id.in_(nominations_ids),
            )
        )
        .all()
    )
    nomination_id_to_reglament_participant_count_type = {}

    for nomination_event_db in nomination_events_db:
        nomination_id_to_reglament_participant_count_type[
            nomination_event_db.nomination_id
        ] = (
            nomination_event_db.reglament,
            len(nomination_event_db.team_participants),
            nomination_event_db.type,
        )

    nominations = []
    for nomination_db in event_db.nominations:
        nomination_schema = NominationGetSchema.from_orm(nomination_db)
        nomination_schema.reglament = (
            nomination_id_to_reglament_participant_count_type.get(nomination_db.id)[0]
        )
        nomination_schema.participant_count = (
            nomination_id_to_reglament_participant_count_type.get(nomination_db.id)[1]
        )
        nomination_schema.kind = nomination_id_to_reglament_participant_count_type.get(
            nomination_db.id
        )[2]
        nominations.append(nomination_schema)

    organizers = [OrganizerGetSchema.from_orm(organizer_db) for organizer_db in event_db.organizers]

    result = EventWithNominationsSchema(event=event_schema, nominations=nominations, organizers=organizers)
    return result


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
    organizer_objects = db.query(Organizer).filter(Organizer.name.in_(event.organizers)).all()

    event_db = Event(
        **event.model_dump(exclude={"organizers"}),
        logo_path=logo_path,
        event_rules=rule_path,
        owner_id=owner_id,
        organizers=organizer_objects,
    )

    db.add(event_db)
    db.commit()
    db.refresh(event_db)
    return event_db.id


def update_event_db(
    db: Session, event_db: type(Event), event_data: EventUpdateSchema
) -> type(Event):
    for var, value in vars(event_data).items():
        if var == "organizers":
            continue
        setattr(event_db, var, value) if value is not None else getattr(event_db, var)
    db.add(event_db)
    db.commit()


def update_event_organizers(db: Session, event_db: Event, event_data: EventUpdateSchema):
    if event_data.organizers is None:
        return

    organizers_db_ids = {org.id for org in event_db.organizers}
    organizers_request_ids = {org.id for org in event_data.organizers}

    added_organizers = organizers_request_ids - organizers_db_ids
    removed_organizers = organizers_db_ids - organizers_request_ids

    existing_organizers_ids = {
        org.id for org in db.query(Organizer).filter(Organizer.id.in_(added_organizers)).all()
    }

    valid_organizers_to_add = added_organizers & existing_organizers_ids

    if removed_organizers:
        db.query(EventOrganizer).filter(
            EventOrganizer.event_id == event_db.id,
            EventOrganizer.organizer_id.in_(removed_organizers)
        ).delete(synchronize_session=False)

    for organizer_id in valid_organizers_to_add:
        link = EventOrganizer(event_id=event_db.id, organizer_id=organizer_id)
        db.add(link)

    db.commit()


def update_logo_db(db: Session, event_db: type(Event), logo_path: str):
    event_db.logo_path = logo_path
    db.add(event_db)
    db.commit()


def update_rules_db(db: Session, event_db: type(Event), rules_path: str):
    event_db.event_rules = rules_path
    db.add(event_db)
    db.commit()


def get_event_with_nominations_and_team_participants_db(
    db: Session, user_id: int, event_db: type(Event), foreign_access: bool = False
):
    nomination_events_db = (
        db.query(NominationEvent).filter(NominationEvent.event_id == event_db.id).all()
    )

    nomination_ids = {
        nomination_event_db.nomination_id
        for nomination_event_db in nomination_events_db
    }
    nominations_db = (
        db.query(Nomination).filter(Nomination.id.in_(nomination_ids)).all()
    )
    nomination_id_to_nomination_db = {
        nomination_db.id: nomination_db for nomination_db in nominations_db
    }

    if foreign_access:
        # администратор с адреса полного доступа — доступ ко всем
        # номинациям мероприятия
        nomination_event_ids_with_user_in_judge_command = {
            nomination_event_db.id for nomination_event_db in nomination_events_db
        }
    else:
        nomination_event_ids_with_user_in_judge_command = set(
            x[0]
            for x in db.query(NominationEventJudge.nomination_event_id)
            .filter(
                cast("ColumnElement[bool]", NominationEventJudge.judge_id == user_id)
            )
            .all()
        )

    result = []
    for nomination_event_db in nomination_events_db:
        result.append(
            {
                "nomination_id": nomination_event_db.nomination_id,
                "nomination_name": nomination_id_to_nomination_db[
                    nomination_event_db.nomination_id
                ].name,
                "in_judge_command": (
                    True
                    if nomination_event_db.id
                    in nomination_event_ids_with_user_in_judge_command
                    else False
                ),
                "team_participants": teams_participants_by_nomination_event_id_db(
                    db,
                    True,
                    nomination_event_db,
                    user_id,
                    foreign_access=foreign_access,
                ),
            }
        )
    return result


def get_event_with_team_participants_db(
    db: Session, user_id: int, event_db: type(Event), foreign_access: bool = False
):
    if foreign_access:
        # администратор с адреса полного доступа — все номинации
        # и все команды мероприятия
        nomination_events_db = (
            db.query(NominationEvent)
            .filter(NominationEvent.event_id == event_db.id)
            .all()
        )
    else:
        nomination_events_db = (
            db.query(NominationEvent)
            .filter(
                NominationEvent.event_id == event_db.id
                and cast(
                    "ColumnElement[bool]", NominationEventJudge.judge_id == user_id
                )
            )
            .all()
        )

    result = []
    for nomination_event_db in nomination_events_db:
        team_data = teams_participants_by_nomination_event_id_db(
            db, True, nomination_event_db, user_id, foreign_access=foreign_access
        )
        if team_data:
            result.append(team_data)
    return result


def get_event_teams_not_related_db(
        db: Session, event_db: Event, offset: int, limit: int, user_id: int | None
):
    """Команды, ещё не привязанные к мероприятию.

    user_id=None — все команды системы (администратор с адреса
    полного доступа); иначе только команды пользователя.
    """
    related_teams_subquery = (
        db.query(TeamParticipant.team_id, TeamParticipant.participant_id)
        .join(TeamParticipantNominationEvent, TeamParticipantNominationEvent.team_participant_id == TeamParticipant.id)
        .join(NominationEvent, NominationEvent.id == TeamParticipantNominationEvent.nomination_event_id)
        .where(NominationEvent.event_id == event_db.id)
        .subquery()
    )

    teams_query = db.query(Team.id, Team.name).where(
        not_(Team.name.like("%default_team%"))
    )
    if user_id is not None:
        teams_query = teams_query.where(Team.creator_id == user_id)
    user_teams_subquery = teams_query.subquery()

    query = (
        db.query(Team.id, Team.name, Participant)
        .join(user_teams_subquery, user_teams_subquery.c.id == Team.id)
        .join(TeamParticipant, TeamParticipant.team_id == Team.id)
        .join(Participant, Participant.id == TeamParticipant.participant_id)
        .outerjoin(related_teams_subquery,
                   and_(related_teams_subquery.c.team_id == Team.id,
                        related_teams_subquery.c.participant_id == Participant.id))
        .where(related_teams_subquery.c.participant_id.is_(None))
        .order_by(Team.id.desc())
        .offset(offset).limit(limit)
    )

    teams_dict = {}

    for row in query.all():
        team_id, team_name, participant = row

        if team_id not in teams_dict:
            teams_dict[team_id] = TeamParticipantsSchema(id=team_id, name=team_name, participants=[])

        teams_dict[team_id].participants.append(
            ParticipantGetSchema.from_orm(participant)
        )

    return list(teams_dict.values())


def delete_event_db(db: Session, event_db: Event):
    db.delete(event_db)
    db.commit()


def get_events_for_api_user_db(db: Session) -> list[type(Event)]:
    """Все мероприятия — для администратора в открытом API."""
    return db.query(Event).order_by(Event.id).all()


def get_events_by_owner_or_ids_db(
    db: Session, owner_id: int, event_ids: list[int]
) -> list[type(Event)]:
    """Мероприятия пользователя открытого API: свои + где он в жюри."""
    return (
        db.query(Event)
        .filter(
            cast(
                "ColumnElement[bool]",
                or_(Event.owner_id == owner_id, Event.id.in_(event_ids)),
            )
        )
        .order_by(Event.id)
        .all()
    )
