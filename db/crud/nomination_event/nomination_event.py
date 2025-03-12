from collections import defaultdict
from typing import cast

from sqlalchemy import and_, not_, exists, select
from sqlalchemy.orm import joinedload
from sqlalchemy.ext.asyncio import AsyncSession

from db.crud.nomination.nomination import delete_nomination_db
from db.models.criteria import Criteria
from db.models.criteria_team import CriteriaTeam
from db.models.event import Event
from db.models.group import Group
from db.models.group_team import GroupTeam
from db.models.match import Match
from db.models.nomination import Nomination
from db.models.nomination_event import NominationEvent
from db.models.nominatuin_event_judge import NominationEventJudge
from db.models.participant import Participant
from db.models.race_round import RaceRound
from db.models.team import Team
from db.models.team_participant import TeamParticipant
from db.models.team_participant_nomination_event import TeamParticipantNominationEvent
from db.models.team_participant_nomination_event_equipment import (
    TeamParticipantNominationEventEquipment,
)
from db.models.team_participant_nomination_event_software import (
    TeamParticipantNominationEventSoftware,
)
from db.models.user import User
from db.schemas.criteria.criteria_create import CriteriaCreateSchema
from db.schemas.equipment.equipment_get import EquipmentGetSchema
from db.schemas.nomination_event.append_nomination_event_criteria import (
    AppendNominationEventCriteriaSchema,
)
from db.schemas.nomination_event.append_nomination_event_group import AppendNominationEventGroupSchema
from db.schemas.nomination_event.append_nomination_event_olympic import (
    AppendNominationEventOlympicSchema,
)
from db.schemas.nomination_event.append_nomination_event_swiss import (
    AppendNominationEventSwissSchema,
)
from db.schemas.nomination_event.append_nomination_event_time import (
    AppendNominationEventTimeSchema,
)
from db.schemas.nomination_event.nomination_event_participant_count import (
    NominationEventParticipantCountSchema,
)
from db.schemas.nomination_event.nomination_event_type import NominationEventType
from db.schemas.nomination_event.nominations_events_teams_participants_schema import (
    NominationsEventsTeamsParticipantsSchema,
)
from db.schemas.nomination_event.update_nomination_event_by_id_schema import (
    NominationEventByIdUpdateSchema,
)
from db.schemas.participant.participant_get import ParticipantGetSchema
from db.schemas.software.software_get import SoftwareGetSchema
from db.schemas.team_participant.team_participant import TeamParticipantsSchema
from db.schemas.user.user_role import UserRole


async def get_nominations_event_participant_count_db(
    db: AsyncSession, event_db: type(Event)
) -> list[NominationEventParticipantCountSchema]:
    res = await db.execute (
        select(NominationEvent)
        .filter(cast("ColumnElement[bool]", NominationEvent.event_id == event_db.id))
    )

    nominations_event_db = res.scalars().all()

    result = []

    for nomination_event_db in nominations_event_db:
        res = await db.execute(
            select(Nomination)
            .filter(Nomination.id == nomination_event_db.nomination_id)
        )
        nomination_db = res.scalars().first()

        result.append(
            NominationEventParticipantCountSchema(
                nomination_name=nomination_db.name,
                type=nomination_event_db.type,
                participant_count=len(nomination_event_db.team_participants),
            )
        )

    return result


async def check_if_nomination_has_participants_db(db: AsyncSession, nomination_event_id: int):
    result = select(exists().where(
            TeamParticipantNominationEvent.nomination_event_id == nomination_event_id
        ))
    tp_nomination_event = await db.execute(result)
    return tp_nomination_event.scalar()


def set_nomination_event_criterias(
    db: AsyncSession, criterias: list[CriteriaCreateSchema], nomination_event_id: int
):
    for criteria in criterias:
        criteria_db = Criteria(
            name=criteria.name,
            max_score=criteria.max_score,
            nomination_event_id=nomination_event_id,
        )
        db.add(criteria_db)


async def append_nomination_for_event_time_db(
    db: AsyncSession,
    nomination_db: type(Nomination),
    event_db: type(Event),
    user_db: type(User),
    judges_db: list[User],
    nomination_event: AppendNominationEventTimeSchema,
):
    nomination_event_db = NominationEvent(
        event_id=event_db.id,
        nomination_id=nomination_db.id,
        registration_finished=False,
        type=NominationEventType.time,
        race_round_amount=nomination_event.race_round_amount,
        reglament=str(nomination_event.append_nomination_event_data.reglament),
    )
    nomination_event_db.judges.append(user_db)
    nomination_event_db.judges.extend(judges_db)
    db.add(nomination_event_db)
    await db.commit()
    await db.refresh(nomination_event_db)


async def append_nomination_for_event_criteria_db(
    db: AsyncSession,
    nomination_db: type(Nomination),
    event_db: type(Event),
    user_db: type(User),
    judges_db: list[User],
    nomination_event: AppendNominationEventCriteriaSchema,
):
    nomination_event_db = NominationEvent(
        event_id=event_db.id,
        nomination_id=nomination_db.id,
        registration_finished=False,
        type=NominationEventType.criteria,
        reglament=str(nomination_event.append_nomination_event_data.reglament),
    )
    nomination_event_db.judges.append(user_db)
    nomination_event_db.judges.extend(judges_db)
    db.add(nomination_event_db)
    await db.commit()
    await db.refresh(nomination_event_db)
    set_nomination_event_criterias(
        db, nomination_event.criterias, nomination_event_db.id
    )
    await db.commit()


async def append_nomination_for_event_group_db(
    db: AsyncSession,
    nomination_db: type(Nomination),
    event_db: type(Event),
    user_db: type(User),
    judges_db: list[User],
    nomination_event: AppendNominationEventGroupSchema,
):
    nomination_event_db = NominationEvent(
        event_id=event_db.id,
        nomination_id=nomination_db.id,
        registration_finished=False,
        type=NominationEventType.group,
        reglament=str(nomination_event.append_nomination_event_data.reglament),
    )
    nomination_event_db.judges.append(user_db)
    nomination_event_db.judges.extend(judges_db)
    db.add(nomination_event_db)
    await db.commit()


async def append_nomination_for_event_olympic_db(
    db: AsyncSession,
    nomination_db: type(Nomination),
    event_db: type(Event),
    user_db: type(User),
    judges_db: list[User],
    nomination_event: AppendNominationEventOlympicSchema,
):
    nomination_event_db = NominationEvent(
        event_id=event_db.id,
        nomination_id=nomination_db.id,
        registration_finished=False,
        type=NominationEventType.olympic,
        reglament=str(nomination_event.append_nomination_event_data.reglament),
    )
    nomination_event_db.judges.append(user_db)
    nomination_event_db.judges.extend(judges_db)
    db.add(nomination_event_db)
    await db.commit()


async def append_nomination_for_event_swiss_db(
    db: AsyncSession,
    nomination_db: type(Nomination),
    event_db: type(Event),
    user_db: type(User),
    judges_db: list[User],
    nomination_event: AppendNominationEventSwissSchema,
):
    nomination_event_db = NominationEvent(
        event_id=event_db.id,
        nomination_id=nomination_db.id,
        registration_finished=False,
        type=NominationEventType.swiss,
        reglament=str(nomination_event.append_nomination_event_data.reglament),
    )
    nomination_event_db.judges.append(user_db)
    nomination_event_db.judges.extend(judges_db)
    db.add(nomination_event_db)
    await db.commit()


async def add_criteria_to_existing_nomination_db(
    db: AsyncSession, nomination_event: NominationEvent, criteria: list[Criteria]
):
    nomination_event.criterias.append(criteria)
    await db.commit()
    await db.refresh(nomination_event)


async def get_nomination_event_db(
    db: AsyncSession,
    nomination_db: type(Nomination),
    event_db: type(Event),
    type_: NominationEventType,
) -> type(NominationEvent) | None:
    result = (select(NominationEvent)
                .filter(
                  and_(
                      NominationEvent.event_id == event_db.id,
                      NominationEvent.nomination_id == nomination_db.id,
                      NominationEvent.type == type_.value,
                    )
                )
              )
    nomination_event_db = (await db.execute(result)).scalars().first()
    await db.refresh(nomination_event_db)

    return nomination_event_db


async def get_nomination_event_by_id_db(
    db: AsyncSession, event_id: int, nomination_id: int
):
    result = await db.execute(select(NominationEvent)
                  .options(joinedload(NominationEvent.judges))
                  .filter(
                      and_(
                          NominationEvent.event_id == event_id,
                          NominationEvent.nomination_id == nomination_id,
                      )
                  )
              )
    return result.scalars().first()


async def get_nomination_events_by_nomination_event_db(
    db: AsyncSession, event_db: type(Event), nomination_db: type(Nomination)
):
    nomination_event_db = await db.execute(
        select(NominationEvent)
        .filter(
            and_(
                event_db.id == NominationEvent.event_id,
                nomination_db.id == NominationEvent.nomination_id,
            )
        )
    )
    return nomination_event_db.scalars().first()


async def get_nominations_events_teams_participants_db(
    db: AsyncSession, events_db: list[type(Event)]
) -> list[NominationsEventsTeamsParticipantsSchema]:
    nomination_event_full_info_list = []
    for event_db in events_db:
        result = await db.execute(
            select(NominationEvent)
            .filter(NominationEvent.event_id == event_db.id)
        )
        nominations_event_db = result.scalars().all()
        for nomination_event_db in nominations_event_db:
            team_ids = set(
                team_participant.team_id
                for team_participant in nomination_event_db.team_participants
            )
            result = await db.execute(
                select(Team)
                .filter(Team.id.in_(team_ids), not_(Team.name.ilike("%default_team%")))
            )
            teams = result.scalars().all()
            result = await db.execute(
                select(Nomination)
                .filter(Nomination.id == nomination_event_db.nomination_id)
            )
            nomination_db = result.scalars().first()
            nomination_event_full_info = NominationsEventsTeamsParticipantsSchema(
                event_name=event_db.name,
                nomination_name=nomination_db.name,
                type=nomination_event_db.type,
                teams=[TeamParticipantsSchema.from_orm(team) for team in teams],
            )
            nomination_event_full_info_list.append(nomination_event_full_info)
    return nomination_event_full_info_list


async def get_all_nominations_events_teams_participants_db(
    db: AsyncSession, offset: int, limit: int
) -> list[NominationsEventsTeamsParticipantsSchema]:
    result = await db.execute(select(Event).offset(offset).limit(limit))
    events_db = result.scalars().all()

    return await get_nominations_events_teams_participants_db(db, events_db)


async def get_nominations_events_teams_participants_by_owner_db(
    db: AsyncSession, offset: int, limit: int, owner_id: int
) -> list[NominationsEventsTeamsParticipantsSchema]:
    result = await db.execute(
        select(Event)
        .filter(cast("ColumnElement[bool]", Event.owner_id == owner_id))
        .offset(offset)
        .limit(limit)
    )
    events_db = result.scalars().all()
    return await get_nominations_events_teams_participants_db(db, events_db)


def finish_event_nomination_registration_db(
    db: AsyncSession, nomination_name: str, event_name: str
):
    event_db = (
        db.query(Event)
        .filter(cast("ColumnElement[bool]", Event.name == event_name))
        .first()
    )
    nomination_db = (
        db.query(Nomination)
        .filter(cast("ColumnElement[bool]", Nomination.name == nomination_name))
        .first()
    )

    nomination_event_db = (
        db.query(NominationEvent)
        .filter(
            and_(
                NominationEvent.nomination_id == nomination_db.id,
                NominationEvent.event_id == event_db.id,
            )
        )
        .first()
    )

    nomination_event_db.registration_finished = True
    db.add(nomination_event_db)
    db.commit()


async def delete_nomination_event_db(db: AsyncSession, nomination_event_db: type(NominationEvent)):
    judges_ids = set(judge_db.id for judge_db in nomination_event_db.judges)
    nomination_events = (await db.execute(select(NominationEventJudge).filter(
        NominationEventJudge.judge_id.in_(judges_ids),
        NominationEventJudge.nomination_event_id == nomination_event_db.id
    ))).scalars().all()
    for nomination_event in nomination_events:
        await db.delete(nomination_event)

    for group in nomination_event_db.groups:
        for team in group.teams:
            await db.delete((await db.execute(select(GroupTeam).filter(
                and_(
                    GroupTeam.tournament_group_id == group.id,
                    GroupTeam.team_id == team.id,
                    )
                )
            )).scalars().first())
        for match in group.matches:
            await db.delete((await db.execute(select(Match).filter(Match.id == match.id))).scalars().first())
        await db.delete((await db.execute(select(Group).filter(Group.id == group.id))).scalars().first()
)
    for criteria in nomination_event_db.criterias:
        for team in criteria.teams:
            await db.delete((await db.execute(select(CriteriaTeam).filter(
                and_(
                    CriteriaTeam.criteria_id == criteria.id,
                    CriteriaTeam.team_id == team.id,
                    )
                )
            )).scalars().first())
        await db.delete((await db.execute(select(Criteria).filter(criteria.id == Criteria.id))).scalars().first())

    for race_round in nomination_event_db.race_rounds:
        await db.delete((await db.execute(select(RaceRound).filter(RaceRound.id == race_round.id))).scalars().first())

    software_ids = []
    equipment_ids = []
    tpnes = (await db.execute(select(TeamParticipantNominationEvent)
        .filter(
            TeamParticipantNominationEvent.nomination_event_id == nomination_event_db.id
        )
        )).scalars().all()
    for tpne in tpnes:
        for software in tpne.softwares:
            software_ids.append(software.id)
        for equipment in tpne.equipments:
            equipment_ids.append(equipment.id)

    tpnes = (await db.execute(select(TeamParticipantNominationEventSoftware).filter(
        TeamParticipantNominationEventSoftware.software_id.in_(software_ids)
    ))).scalars().all()
    for row in tpnes:
        await db.delete(row)
    
    tpnee = (await db.execute(select(TeamParticipantNominationEventEquipment).filter(
        TeamParticipantNominationEventEquipment.equipment_id.in_(equipment_ids)
    ))).scalars().all()
    for row in tpnee:
        await db.delete(row)

    tpne = (await db.execute(select(TeamParticipantNominationEvent).filter(
        TeamParticipantNominationEvent.nomination_event_id == nomination_event_db.id
    ))).scalars().all()
    for row in tpne:
        await db.delete(row)
    await db.commit()

    await db.delete(nomination_event_db)
    await db.commit()
    await db.refresh(nomination_event_db)

    result = await (
        db.execute(select(Nomination)
        .filter(Nomination.id == nomination_event_db.nomination_id)
        )
    )
    nomination_db = result.scalars().all()
    for ndb in nomination_db:
        await delete_nomination_db(db, ndb)


async def start_tournament(db: AsyncSession, nomination_event_db: type(NominationEvent)):
    nomination_event_db.tournament_started = True
    db.add(nomination_event_db)
    await db.commit()


async def close_registration_nomination_event_db(
    db: AsyncSession, nomination_event_db: type(NominationEvent)
):
    nomination_event_db.registration_finished = True
    db.add(nomination_event_db)
    await db.commit()
    await db.refresh(nomination_event_db)


async def open_registration_nomination_event_db(
    db: AsyncSession, nomination_event_db: type(NominationEvent)
):
    nomination_event_db.registration_finished = False
    db.add(nomination_event_db)
    await db.commit()


def get_judge_command_ids_db(nomination_event_db: type(NominationEvent)):
    return set(judge_db.id for judge_db in nomination_event_db.judges)


async def teams_participants_by_nomination_event_id_db(
    db: AsyncSession,
    related: bool,
    nomination_event_db: type(NominationEvent),
    user_id: int,
    team_id: int = None,
):
    team_participants = []
    if related:
        team_participants = nomination_event_db.team_participants
    if not related:
        related_team_participants_ids = [
            team_participant_db.id
            for team_participant_db in nomination_event_db.team_participants
        ]
        team_participants = (await (
            db.execute(select(TeamParticipant)
            .filter(not_(TeamParticipant.id.in_(related_team_participants_ids)))))
        ).scalars().all()

    if team_id:
        team_participants = list(
            filter(
                lambda participant: team_id is None or participant.team_id == team_id,
                team_participants,
            )
        )
    team_id_to_participant_ids = defaultdict(list)
    teams = (await db.execute(select(Team))).scalars().all()
    teams_db = {team_db.id: team_db for team_db in teams}
    participants = (await db.execute(select(Participant))).scalars().all()
    participants_db = {
        participant_db.id: participant_db
        for participant_db in participants
    }

    for team_participant_db in team_participants:
        team_id = team_participant_db.team_id
        participant_id = team_participant_db.participant_id

        team_id_to_participant_ids[team_id].append(participant_id)

    team_id_to_participant_ids = dict(team_id_to_participant_ids)

    team_participant_id_to_participant_id = {
        team_participant_db.id: team_participant_db.participant_id
        for team_participant_db in nomination_event_db.team_participants
    }

    team_participants_nomination_event_db = ( await db.execute(select(TeamParticipantNominationEvent)
        .filter(
            TeamParticipantNominationEvent.nomination_event_id == nomination_event_db.id
        ))
    ).scalars().all()

    participant_id_to_data = {
        team_participant_id_to_participant_id[tpne.team_participant_id]: {
            "softwares": tpne.softwares,
            "equipments": tpne.equipments,
            "supervisor_data": {
                "supervisor_first_name": tpne.supervisor_first_name,
                "supervisor_second_name": tpne.supervisor_second_name,
                "supervisor_third_name": tpne.supervisor_third_name,
            },
            "educational_institution": {
                "educational_institution": tpne.educational_institution,
                "additional_educational_institution": tpne.additional_educational_institution,
            },
        }
        for tpne in team_participants_nomination_event_db
    }

    result = []
    judge_ids = [judge.id for judge in nomination_event_db.judges]

    for team_id in team_id_to_participant_ids.keys():
        if "default_team" in teams_db[team_id].name or (
            teams_db[team_id].creator_id != user_id and user_id not in judge_ids
        ):
            continue

        result.append(
            {
                "team": {
                    "id": teams_db[team_id].id,
                    "name": teams_db[team_id].name,
                    "creator_id": teams_db[team_id].creator_id,
                    "participants": [
                        {
                            "participant_data": ParticipantGetSchema.from_orm(
                                participants_db[participant_id]
                            ),
                            "participant_additional_data": (
                                {
                                    "softwares": [
                                        SoftwareGetSchema.from_orm(software_db)
                                        for software_db in participant_id_to_data[
                                            participant_id
                                        ]["softwares"]
                                    ],
                                    "equipments": [
                                        EquipmentGetSchema.from_orm(equipment_db)
                                        for equipment_db in participant_id_to_data[
                                            participant_id
                                        ]["equipments"]
                                    ],
                                    "supervisor_data": {
                                        "supervisor_first_name": participant_id_to_data[
                                            participant_id
                                        ]["supervisor_data"]["supervisor_first_name"],
                                        "supervisor_second_name": participant_id_to_data[
                                            participant_id
                                        ][
                                            "supervisor_data"
                                        ][
                                            "supervisor_second_name"
                                        ],
                                        "supervisor_third_name": participant_id_to_data[
                                            participant_id
                                        ]["supervisor_data"]["supervisor_third_name"],
                                    },
                                    "educational_institution": {
                                        "educational_institution": participant_id_to_data[
                                            participant_id
                                        ][
                                            "educational_institution"
                                        ][
                                            "educational_institution"
                                        ],
                                        "additional_educational_institution": participant_id_to_data[
                                            participant_id
                                        ][
                                            "educational_institution"
                                        ][
                                            "additional_educational_institution"
                                        ],
                                    },
                                }
                                if related
                                else None
                            ),
                        }
                        for participant_id in team_id_to_participant_ids[team_id]
                    ],
                }
            }
        )
    return result


async def update_nomination_event_db(
    db: AsyncSession,
    nomination_event_db: type(NominationEvent),
    nomination_event_update_data: NominationEventByIdUpdateSchema,
):
    if nomination_event_update_data.reglament is not None:
        nomination_event_update_data.reglament = str(
            nomination_event_update_data.reglament
        )
        nomination_event_db.reglament = nomination_event_update_data.reglament

    if nomination_event_update_data.nomination_name is not None:
        nomination_db = (await db.execute(select((Nomination)
            .filter(Nomination.id == nomination_event_db.nomination_id)))
        ).scalars().first()
        nomination_db.name = (
            nomination_event_update_data.nomination_name
            if nomination_event_update_data.nomination_name is not None
            else nomination_db.name
        )

        db.add(nomination_db)

    if nomination_event_update_data.judges_ids is not None:
        judges = (await db.execute(select(User)
            .filter(
                and_(
                    User.id.in_(nomination_event_update_data.judges_ids),
                    User.role == UserRole.judge,
                    )
                )
            )
        ).scalars().all()
        nomination_event_db.judges.clear()
        nomination_event_db.judges.extend(judges)

    db.add(nomination_event_db)
    await db.commit()


async def save_update_nomination_event_db(db: AsyncSession, nomination_event: NominationEvent, rounds_num: int):
    nomination_event.race_round_amount = rounds_num
    await db.commit()
