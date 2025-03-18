from sqlalchemy.ext.asyncio import AsyncSession
from db.crud.participant_nomination_event.participant_nomination_event import get_participants_of_nomination_event_by_team_db
from db.models.nomination_event import NominationEvent
from db.models.team import Team
from db.schemas.participant.participant_full_name import GetParticipantFullName
from db.schemas.team.team_get import TeamGetSchema
from db.schemas.team_nomination_event.get_team_with_score import GetTeamWithScoreSchema
from db.schemas.team_nomination_event.get_team_with_score_and_points import GetTeamWithScoreAndPointsSchema
from db.schemas.team_nomination_event.get_team_with_swiss_criterias import GetTeamWithSwissCriteriaSchema
from db.schemas.team_nomination_event.team_with_nomination_event_participants import TeamWithNominationEventParticipants


async def to_team_with_nomination_participants_schema(
    db: AsyncSession, team_db: Team, nomination_event_db: type(NominationEvent)
):
    team_schema = TeamGetSchema.from_orm(team_db)
    participants_db = await get_participants_of_nomination_event_by_team_db(db, team_db, nomination_event_db)
    participants_schema = [GetParticipantFullName.from_orm(participant) for participant in participants_db]

    return TeamWithNominationEventParticipants(
        team=team_schema,
        participants=participants_schema
    )


async def to_get_team_with_score(
    db: AsyncSession, team_db: Team, nomination_event_db: type(NominationEvent), score: int, standing: int
):
    team_schema = await to_team_with_nomination_participants_schema(db, team_db, nomination_event_db)
    return GetTeamWithScoreSchema(
        team=team_schema,
        score=score,
        standing=standing
    )


async def to_get_team_with_score_and_points(
    db: AsyncSession, team_db: Team, nomination_event_db: type(NominationEvent), score: int, standing: int
):
    team_schema = await to_team_with_nomination_participants_schema(db, team_db, nomination_event_db)
    return GetTeamWithScoreAndPointsSchema(
        team=team_schema,
        score=score,
        points=None,
        standing=standing
    )


async def to_get_team_with_swiss_criteria(
    db: AsyncSession, team_db: Team, nomination_event_db: type(NominationEvent), score: int
):
    team_schema = await to_team_with_nomination_participants_schema(db, team_db, nomination_event_db)
    return GetTeamWithSwissCriteriaSchema(
        team=team_schema,
        score=score,
        standing=None,
        point_diff=None,
        tiebreak=None,
        buchholz=None
    )
