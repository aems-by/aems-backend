from typing import cast

from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import and_, or_, not_, true, false, desc, exists, select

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


async def get_events_with_nominations_db(
    db: AsyncSession,
    published: bool | None,
    event_name_chars: str | None,
    levels: list[str],
    offset: int,
    limit: int,
) -> list[EventWithNominationsSchema]:
    events_db = select(Event)

    if published is not None:
        events_db = events_db.filter(
                Event.published.is_(published))

    if event_name_chars is not None:
        events_db = events_db.filter(Event.name.ilike(f"%{event_name_chars}%"))

    if len(levels) != 0:
        events_db = events_db.filter(Event.event_level.in_(levels))

    events_db = (await db.execute(
        events_db.order_by(desc(cast("ColumnElement[int]", Event.id)))
        .offset(offset)
        .limit(limit)
        )
    ).scalars().all()
    return await get_events_with_nominations(
        db,
        events_db,
    )


async def get_events_with_nominations_by_judge_in_command_db(
    db: AsyncSession,
    user_id: int,
    published: bool,
    event_name_chars: str | None,
    levels: list[str],
    offset: int,
    limit: int,
):
    events_db = select(Event)
    if published is not None:
        events_db = events_db.filter(Event.published.is_(published))

    if event_name_chars is not None:
        events_db = events_db.filter(Event.name.ilike(f"%{event_name_chars}%"))

    nomination_events_db = await get_nomination_events_db_where_user_is_in_judge_command(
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

    events_db = (await db.execute(
        events_db.order_by(desc(cast("ColumnElement[int]", Event.id)))
        .offset(offset)
        .limit(limit)
        )
    ).scalars().all()

    nomination_ids = get_nomination_ids_where_user_is_in_judge_command(
        nomination_events_db
    )
    return await get_events_with_nominations_by_judge_command(db, events_db, nomination_ids)


async def get_events_with_nominations_by_judge_command(
    db: AsyncSession, events_db: list[type(Event)], nomination_ids
) -> list[EventWithNominationsSchema]:
    result = []
    events_ids = [event_db.id for event_db in events_db]
    nomination_event = (await db.execute(select(NominationEvent)
        .filter(NominationEvent.event_id.in_(events_ids)))).scalars().all()
    event_id_nomination_id_to_nomination_event_db = {
        (
            nomination_event_db.event_id,
            nomination_event_db.nomination_id,
        ): nomination_event_db
        for nomination_event_db in nomination_event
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


async def get_events_with_nominations_by_owner_db(
    db: AsyncSession,
    is_owner: bool | None,
    user_id: int,
    published: bool | None,
    event_name_chars: str | None,
    levels: list[str],
    offset: int,
    limit: int,
) -> list[EventWithNominationsSchema]:
    events_db = select(Event)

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
        events_db = events_db.filter(Event.published.is_(published))

    if event_name_chars is not None:
        events_db = events_db.filter(Event.name.ilike(f"%{event_name_chars}%"))

    if len(levels) != 0:
        events_db = events_db.filter(Event.event_level.in_(levels))

    events_db = (await db.execute(
        events_db.order_by(desc(cast("ColumnElement[int]", Event.id)))
        .offset(offset)
        .limit(limit)
        )
    ).scalars().all()

    return await get_events_with_nominations(db, events_db)


async def get_events_with_nominations(
    db: AsyncSession,
    events_db: list[type(Event)],
) -> list[EventWithNominationsSchema]:
    
    result = []
    events_ids = [event_db.id for event_db in events_db]
    nomination_event = (await db.execute(select(NominationEvent)
        .filter(NominationEvent.event_id.in_(events_ids)))).scalars().all()
    event_id_nomination_id_to_nomination_event_db = {
        (
            nomination_event_db.event_id,
            nomination_event_db.nomination_id,
        ): nomination_event_db
        for nomination_event_db in nomination_event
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


async def get_events_judged_nominations_db(
    db: AsyncSession, event_db: Event, user_id: int
) -> list:
    nominations_db = (await db.execute(
        select(NominationEvent, Nomination)
        .join(Nomination, Nomination.id == NominationEvent.nomination_id)
        .filter(
            NominationEvent.event_id == event_db.id,
            or_(
                NominationEvent.judges.any(User.id == user_id),
                event_db.owner_id == user_id
                )
            )
        )
    )

    return nominations_db.scalars().all()


async def check_if_user_judge_in_event_db(db: AsyncSession, event_id: int, user_id: int):
    result = await db.execute(
        select(exists().where(
            NominationEvent.event_id == event_id,
            NominationEvent.judges.any(User.id == user_id)
        ))
    )
    return result.scalar_one_or_none()
  

async def get_nomination_events_db_where_user_is_in_judge_command(db: AsyncSession, user_id: int):
    nomination_events_judge_db = (
        (await db.execute(select(NominationEventJudge)
        .filter(cast("ColumnElement[bool]", NominationEventJudge.judge_id == user_id))))
        .scalars().all()
    )
    nomination_events_ids = set()
    for nomination_event_judge_db in nomination_events_judge_db:
        nomination_events_ids.add(nomination_event_judge_db.nomination_event_id)
    nomination_events_db = (
        (await db.execute(select(NominationEvent)
        .filter(NominationEvent.id.in_(nomination_events_ids))))
        .scalars().all()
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
    db: AsyncSession,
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


async def get_event_by_name_db(db: AsyncSession, name: str) -> type(Event) | None:
    event_db = (await db.execute(select(Event).filter(cast("ColumnElement[bool]", Event.name == name)))).scalars().first()
    return event_db


async def get_event_by_id_db(db: AsyncSession, event_id: int) -> type(Event) | None:
    result = select(Event).filter(cast("ColumnElement[bool]", Event.id == event_id))
    event_db = (await db.execute(result)).scalars().first()
    await db.refresh(event_db)
    return event_db


async def get_event_by_id_with_nominations_db(db: AsyncSession, event_db: type(Event)):
    educational_institution = event_db.owner.educational_institution
    event_schema = EventGetSchema.from_orm(event_db)
    event_schema.educational_institution = educational_institution

    nominations_ids = [nomination_db.id for nomination_db in event_db.nominations]

    nomination_events_db = (await db.execute(
        select(NominationEvent)
        .filter(
            and_(
                NominationEvent.event_id == event_db.id,
                NominationEvent.nomination_id.in_(nominations_ids),
                )
            )
        )
    ).scalars().all()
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


def get_all_events_by_owner_db(db: AsyncSession, owner_id: int) -> list[type(Event)]:
    events_db = (
        db.query(Event)
        .filter(cast("ColumnElement[bool]", Event.owner_id == owner_id))
        .all()
    )
    return events_db


async def create_event_db(
    db: AsyncSession, event: EventCreateSchema, logo_path: str, rule_path: str, owner_id: int
):
    result = await db.execute(select(Organizer).filter(Organizer.name.in_(event.organizers)))
    organizer_objects = result.scalars().all()

    event_db = Event(
        **event.model_dump(exclude={"organizers"}),
        logo_path=logo_path,
        event_rules=rule_path,
        owner_id=owner_id,
        organizers=organizer_objects,
    )

    db.add(event_db)
    await db.commit()
    await db.refresh(event_db)
    return event_db.id


async def update_event_db(
    db: AsyncSession, event_db: type(Event), event_data: EventUpdateSchema
) -> type(Event):
    for var, value in vars(event_data).items():
        if var == "organizers":
            continue
        setattr(event_db, var, value) if value is not None else getattr(event_db, var)
    db.add(event_db)
    await db.commit()


async def update_event_organizers(
    db: AsyncSession, event_db: Event, event_data: EventUpdateSchema
):
    if event_data.organizers is None:
        return

    organizers_db_ids = {org.id for org in event_db.organizers}
    organizers_request_ids = {org.id for org in event_data.organizers}

    added_organizers = organizers_request_ids - organizers_db_ids
    removed_organizers = organizers_db_ids - organizers_request_ids

    if added_organizers:
        result = await db.execute(
            select(Organizer.id).where(Organizer.id.in_(added_organizers))
        )
        existing_organizers_ids = {row[0] for row in result.all()}
        valid_organizers_to_add = added_organizers & existing_organizers_ids
    else:
        valid_organizers_to_add = set()

    if removed_organizers:
        await db.execute(
            EventOrganizer.__table__.delete().where(
                EventOrganizer.event_id == event_db.id,
                EventOrganizer.organizer_id.in_(removed_organizers),
            )
        )

    for organizer_id in valid_organizers_to_add:
        link = EventOrganizer(event_id=event_db.id, organizer_id=organizer_id)
        db.add(link)

    await db.commit()


async def update_logo_db(db: AsyncSession, event_db: type(Event), logo_path: str):
    event_db.logo_path = logo_path
    db.add(event_db)
    await db.commit()


async def update_rules_db(db: AsyncSession, event_db: type(Event), rules_path: str):
    event_db.event_rules = rules_path
    db.add(event_db)
    await db.commit()


async def get_event_with_nominations_and_team_participants_db(
    db: AsyncSession, user_id: int, event_db: type(Event)
):
    result = await db.execute(select(NominationEvent).filter(NominationEvent.event_id == event_db.id))
    nomination_events_db = result.scalars().all()

    nomination_ids = {
        nomination_event_db.nomination_id
        for nomination_event_db in nomination_events_db
    }

    result = await db.execute(select(Nomination).filter(Nomination.id.in_(nomination_ids)))
    nominations_db = result.scalars().all()

    nomination_id_to_nomination_db = {
        nomination_db.id: nomination_db for nomination_db in nominations_db
    }

    result = await db.execute(select(NominationEventJudge.nomination_event_id)
        .filter(cast("ColumnElement[bool]", NominationEventJudge.judge_id == user_id)))
    nomination_event_ids_with_user_in_judge_command = set(
        x[0]
        for x in result.scalars().all()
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
                "team_participants": await teams_participants_by_nomination_event_id_db(
                    db, True, nomination_event_db, user_id
                ),
            }
        )
    return result


async def get_event_with_team_participants_db(
    db: AsyncSession, user_id: int, event_db: type(Event)
):
    result = await db.execute(select(NominationEvent)
        .filter(
            NominationEvent.event_id == event_db.id
            and cast("ColumnElement[bool]", NominationEventJudge.judge_id == user_id)
        )
    )
    nomination_events_db = result.scalars().all()

    result = []
    for nomination_event_db in nomination_events_db:
        team_data = await teams_participants_by_nomination_event_id_db(
            db, True, nomination_event_db, user_id
        )
        if team_data:
            result.append(team_data)
    return result


async def get_event_teams_not_related_db(
        db: AsyncSession, event_db: Event, offset: int, limit: int, user_id: int
):
    related_teams_subquery = (select(TeamParticipant.team_id, TeamParticipant.participant_id)
        .join(TeamParticipantNominationEvent, TeamParticipantNominationEvent.team_participant_id == TeamParticipant.id)
        .join(NominationEvent, NominationEvent.id == TeamParticipantNominationEvent.nomination_event_id)
        .where(NominationEvent.event_id == event_db.id)
        .subquery())

    user_teams_subquery = (select(Team.id, Team.name)
        .where(and_(Team.creator_id == user_id, not_(Team.name.like("%default_team%"))))
        .subquery()
    )

    result = (select(Team.id, Team.name, Participant)
        .join(user_teams_subquery, user_teams_subquery.c.id == Team.id)
        .join(TeamParticipant, TeamParticipant.team_id == Team.id)
        .join(Participant, Participant.id == TeamParticipant.participant_id)
        .outerjoin(related_teams_subquery,
                   and_(related_teams_subquery.c.team_id == Team.id,
                        related_teams_subquery.c.participant_id == Participant.id))
        .where(related_teams_subquery.c.participant_id.is_(None))
        .order_by(Team.id.desc())
        .offset(offset).limit(limit))
    
    query = (await db.execute(result))

    teams_dict = {}

    for row in query.scalars().all():
        team_id, team_name, participant = row

        if team_id not in teams_dict:
            teams_dict[team_id] = TeamParticipantsSchema(id=team_id, name=team_name, participants=[])

        teams_dict[team_id].participants.append(
            ParticipantGetSchema.from_orm(participant)
        )

    return list(teams_dict.values())


async def delete_event_db(db: AsyncSession, event_db: Event):
    await db.delete(event_db)
    await db.commit()
