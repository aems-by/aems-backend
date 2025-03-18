from sqlalchemy import and_, select, delete
from sqlalchemy.ext.asyncio import AsyncSession
from db.models.equipment import Equipment

from db.models.participant import Participant
from db.models.software import Software
from db.models.team import Team
from db.models.team_participant import TeamParticipant
from db.models.team_participant_nomination_event import TeamParticipantNominationEvent
from db.models.team_participant_nomination_event_equipment import (
    TeamParticipantNominationEventEquipment,
)
from db.models.team_participant_nomination_event_software import (
    TeamParticipantNominationEventSoftware,
)
from db.schemas.participant.participant_get import ParticipantGetSchema


async def get_team_participant_db(
    db: AsyncSession, team_db: type(Team), participant_db: type(Participant)
):
    team_participant_db = await db.execute(
        select(TeamParticipant)
        .filter(
            and_(
                TeamParticipant.team_id == team_db.id,
                TeamParticipant.participant_id == participant_db.id,
            )
        )
    )
    return team_participant_db.scalars().first()


def get_emails_of_teams_participants_db(teams: list[type(Team)]) -> list[str]:
    participants_emails = []
    for team_db in teams:
        for participant in team_db.participants:
            participants_emails.append(participant.email)
    return participants_emails


async def append_participant_to_team_db(
    db: AsyncSession, participant_db: type(Participant), team_db: type(Team)
):
    participant_db.teams.append(team_db)
    db.add(participant_db)
    await db.commit()
    await db.refresh(participant_db)


async def append_participants_to_team_db(
    db: AsyncSession, participants_dbs: set[type(Participant)], team_db: type(Team)
):
    for participant_db in participants_dbs:
        participant_db.teams.append(team_db)
        db.add(participant_db)

    await db.commit()


async def delete_participant_from_team_db(
    db: AsyncSession, participant_db: type(Participant), team_db: type(Team)
):
    participant_db.teams.remove(team_db)
    db.add(participant_db)
    await db.commit()
    await db.refresh(participant_db)


async def delete_team_participant_from_all_event_nominations_db(
    db: AsyncSession, team_participant_db: type(TeamParticipant)
):
    result = await db.execute(
        select(TeamParticipantNominationEvent)
        .filter(TeamParticipantNominationEvent.team_participant_id == team_participant_db.id)
    )
    team_participant_nomination_event_db = result.scalars().all()

    if team_participant_nomination_event_db:
        for nomination_event in team_participant_nomination_event_db:
            await db.execute(
                delete(TeamParticipantNominationEventSoftware).where(
                    TeamParticipantNominationEventSoftware.team_participant_nomination_event_id == nomination_event.id
                )
            )

            await db.execute(
                delete(TeamParticipantNominationEventEquipment).where(
                    TeamParticipantNominationEventEquipment.team_participant_nomination_event_id == nomination_event.id
                )
            )
            await db.delete(nomination_event)
        await db.commit()


async def delete_team_participants_list_from_all_event_nominations_db(
    db: AsyncSession, team_participants_ids: list[int]
):
    if not team_participants_ids:
        return

    team_participant_nomination_event_ids = (
        await db.scalars(
            select(TeamParticipantNominationEvent.id).where(
                TeamParticipantNominationEvent.team_participant_id.in_(team_participants_ids)
            )
        )
    )
    team_participant_nomination_event_ids = team_participant_nomination_event_ids.all()

    if team_participant_nomination_event_ids:
        await delete_team_participants_software(db, team_participant_nomination_event_ids)
        await delete_team_participants_equipment(db, team_participant_nomination_event_ids)

        await db.execute(
            delete(TeamParticipantNominationEvent).where(
                TeamParticipantNominationEvent.id.in_(team_participant_nomination_event_ids)
            )
        )

        await db.commit()


async def delete_team_participants_list_db(
    db: AsyncSession, team_participants_ids: list[int]
):
    if not team_participants_ids:
        return

    await db.execute(
       delete(TeamParticipant)
        .filter(TeamParticipant.id.in_(team_participants_ids))
    )

    await db.commit()


async def get_participants_by_relation_to_nomination_event_team_db(
    db: AsyncSession, nomination_event_db, team_db, related
):
    related_participant_ids = {
        team_participant_db.participant_id
        for team_participant_db in nomination_event_db.team_participants
        if team_participant_db.team_id == team_db.id
    }

    result = await db.execute(
        select(TeamParticipant.participant_id).where(TeamParticipant.team_id == team_db.id)
    )
    all_participants_ids = set(result.scalars().all())

    participant_ids = related_participant_ids if related else all_participants_ids - related_participant_ids

    if not participant_ids:
        return []

    result = await db.execute(select(Participant).where(Participant.id.in_(participant_ids)))
    participants_db = result.scalars().all()

    return [ParticipantGetSchema.from_orm(participant_db) for participant_db in participants_db]


async def delete_team_participants_software(
    db: AsyncSession, team_participant_nomination_event_ids
):
    if not team_participant_nomination_event_ids:
        return

    nomination_softwares_ids = (
        await db.scalars(
            select(TeamParticipantNominationEventSoftware.software_id).where(
                TeamParticipantNominationEventSoftware.team_participant_nomination_event_id.in_(
                    team_participant_nomination_event_ids
                )
            )
        )
    )
    nomination_softwares_ids = nomination_softwares_ids.all()

    if nomination_softwares_ids:
        await db.execute(
            delete(TeamParticipantNominationEventSoftware).where(
                TeamParticipantNominationEventSoftware.software_id.in_(nomination_softwares_ids)
            )
        )
        await db.execute(
            delete(Software).where(
                Software.id.in_(nomination_softwares_ids)
            )
        )
        await db.commit()


async def delete_team_participants_equipment(
    db: AsyncSession, team_participant_nomination_event_ids
):
    if not team_participant_nomination_event_ids:
        return

    nomination_equipment_ids = (
        await db.scalars(
            select(TeamParticipantNominationEventEquipment.equipment_id).where(
                TeamParticipantNominationEventEquipment.team_participant_nomination_event_id.in_(
                    team_participant_nomination_event_ids
                )
            )
        )
    )
    nomination_equipment_ids = nomination_equipment_ids.all()

    if nomination_equipment_ids:
        await db.execute(
            delete(TeamParticipantNominationEventEquipment).where(
                TeamParticipantNominationEventEquipment.equipment_id.in_(nomination_equipment_ids)
            )
        )
        await db.execute(
            delete(Equipment).where(
                Equipment.id.in_(nomination_equipment_ids)
            )
        )
        await db.commit()
