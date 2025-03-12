from sqlalchemy import and_, not_, select
from sqlalchemy.ext.asyncio import AsyncSession

from db.models.nomination_event import NominationEvent
from db.models.participant import Participant
from db.models.team import Team
from db.models.team_participant import TeamParticipant
from db.models.team_participant_nomination_event import TeamParticipantNominationEvent
from db.models.team_participant_nomination_event_equipment import (
    TeamParticipantNominationEventEquipment,
)
from db.models.team_participant_nomination_event_software import (
    TeamParticipantNominationEventSoftware,
)


async def get_nomination_event_teams_db(
    db: AsyncSession, nomination_event_db: NominationEvent
):
    team_ids = {p.team_id for p in nomination_event_db.team_participants}

    result = await db.execute(
        select(Team).where(
            Team.id.in_(team_ids),
            not_(Team.name.ilike("%default_team%"))
        )
    )
    teams_db = result.scalars().all()
    return teams_db


def get_nomination_event_team_by_name_db(
    db: AsyncSession, nomination_event_db: type(NominationEvent), team_name: str
):
    team_participant_ids = [tp.id for tp in nomination_event_db.team_participants]

    team = (
        db.query(Team)
        .join(TeamParticipant)
        .filter(
            and_(TeamParticipant.id.in_(team_participant_ids), Team.name == team_name)
        )
        .first()
    )
    return team


async def delete_team_from_nomination_event_db(
    db: AsyncSession,
    nomination_event_db: type(NominationEvent),
    participants_db: list[type(Participant)],
):
    team_participant_ids = [
        team_participant_db.id
        for team_participant_db in nomination_event_db.team_participants
        if team_participant_db.participant_id
        in {participant.id for participant in participants_db}
    ]

    # Удаление связанных записей в TeamParticipantNominationEventSoftware
    tpnes = (await db.execute(select((TeamParticipantNominationEventSoftware).filter(
        TeamParticipantNominationEventSoftware.team_participant_nomination_event_id.in_(
            db.query(TeamParticipantNominationEvent.id).filter(
                TeamParticipantNominationEvent.nomination_event_id
                == nomination_event_db.id,
                TeamParticipantNominationEvent.team_participant_id.in_(
                    team_participant_ids
                ),
            )
        ))))).scalars().all()
    for tpne in tpnes:
        await db.delete(tpne)



    # Удаление связанных записей в TeamParticipantNominationEventEquipment
    tpnees = (await db.execute(select(TeamParticipantNominationEventEquipment).filter(
        TeamParticipantNominationEventEquipment.team_participant_nomination_event_id.in_(
            db.query(TeamParticipantNominationEvent.id).filter(
                TeamParticipantNominationEvent.nomination_event_id
                == nomination_event_db.id,
                TeamParticipantNominationEvent.team_participant_id.in_(
                    team_participant_ids
                ),
            )
        )
    ))).scalars().all()
    for tpne in tpnees:
        await db.delete(tpne)

    # Удаление записей в TeamParticipantNominationEvent
    tpne = (await db.execute(select(TeamParticipantNominationEvent).filter(
        TeamParticipantNominationEvent.nomination_event_id == nomination_event_db.id,
        TeamParticipantNominationEvent.team_participant_id.in_(team_participant_ids),
    ))).scalars().all()
    for tpn in tpne:
        await db.delete(tpn)

    await db.commit()

