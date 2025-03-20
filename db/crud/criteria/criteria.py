import logging
from datetime import datetime, timezone
from typing import List, cast

from sqlalchemy import and_, select
from sqlalchemy.ext.asyncio import AsyncSession

from db.crud.team_nomination_event.team_nomination_event import (
    get_nomination_event_teams_db,
)
from sqlalchemy import ColumnElement
from db.models.criteria import Criteria
from db.models.criteria_judge import CriteriaJudge
from db.models.criteria_team import CriteriaTeam
from db.models.nomination_event import NominationEvent
from db.models.participant import Participant
from db.models.team import Team
from db.models.team_participant import TeamParticipant
from db.schemas.criteria.criteria_create import CriteriaCreateSchema
from db.schemas.criteria.criteria_get import CriteriaGetSchema
from db.schemas.criteria.criteria_team_get import CriteriaTeamGetSchema
from routes import team_participant


async def start_criteria_stage_db(db: AsyncSession, nomination_event_db: type(NominationEvent)):
    nomination_event_db.tournament_started = True
    db.add(nomination_event_db)

    teams_db = await get_nomination_event_teams_db(db, nomination_event_db)
    for criteria in nomination_event_db.criterias:
        for team_db in teams_db:
            criteria.teams.append(team_db)
            db.add(criteria)
    await db.commit()


async def check_all_criterias_set_db(db: AsyncSession, nomination_event_db: type(NominationEvent)):
    criterias_ids = set(criteria_db.id for criteria_db in nomination_event_db.criterias)
    result = await db.execute(select(CriteriaTeam).filter(CriteriaTeam.criteria_id.in_(criterias_ids)))
    team_criteria_db = result.scalars().all()
    for team_criteria_db in team_criteria_db:
        if team_criteria_db.score is None:
            return False
    return True


async def finish_criteria_stage_db(db: AsyncSession, nomination_event_db: type(NominationEvent)):
    nomination_event_db.tournament_started = True
    nomination_event_db.criteria_stage_finished = True

    nomination_event_db.stage_finished_datetime = datetime.now(timezone.utc).replace(tzinfo=None)

    db.add(nomination_event_db)
    await db.commit()


async def get_team_criteria_db(db: AsyncSession, team_db: type(Team), criteria_db: type(Criteria)):
    result = await db.execute(
        select(CriteriaTeam).filter(
            and_(
                CriteriaTeam.team_id == team_db.id,
                CriteriaTeam.criteria_id == criteria_db.id,
            )
        )
    )
    return result.scalars().first()


async def set_criteria_result_db(
        db: AsyncSession, team_criteria_db: CriteriaTeam, judge_id: int, score: int, criteria_stage_finished: bool
):
    if criteria_stage_finished:
        team_criteria_db.score = score
        db.add(team_criteria_db)
        await db.commit()
        await db.refresh(team_criteria_db)
    else:
        result = await db.execute(
            select(CriteriaJudge).filter_by(
                judge_id=judge_id,
                team_id=team_criteria_db.team_id,
                criteria_id=team_criteria_db.criteria_id
            )
        )
        judge_note = result.scalars().first()

        if judge_note is None:
            criteria_judge_db = CriteriaJudge(
                judge_id=judge_id,
                team_id=team_criteria_db.team_id,
                criteria_id=team_criteria_db.criteria_id,
                score=score
            )
            db.add(criteria_judge_db)
        else:
            judge_note.score = score

        await db.commit()
        await db.refresh(team_criteria_db)

        await update_or_create_average_score(db, team_criteria_db.team_id, team_criteria_db.criteria_id)


async def update_or_create_average_score(db: AsyncSession, team_id: int, criteria_id: int):
    result = await db.execute(
        select(CriteriaJudge.score).filter(
            CriteriaJudge.team_id == team_id,
            CriteriaJudge.criteria_id == criteria_id
        )
    )
    scores = [row[0] for row in result.all()]

    average = sum(scores) / len(scores) if scores else 0

    result = await db.execute(
        select(CriteriaTeam).filter_by(team_id=team_id, criteria_id=criteria_id)
    )
    criteria_team_db = result.scalars().first()

    if criteria_team_db:
        criteria_team_db.score = average
    else:
        criteria_team_db = CriteriaTeam(
            team_id=team_id,
            criteria_id=criteria_id,
            score=average
        )
        db.add(criteria_team_db)

    await db.commit()


async def get_criteria_by_id_db(db: AsyncSession, criteria_id: int):
    result = await db.execute(select(Criteria).where(Criteria.id == criteria_id))
    return result.scalars().first()


def get_nomination_event_criterias_ids_db(nomination_event_db: type(NominationEvent)):
    return set(x.id for x in nomination_event_db.criterias)


def get_nomination_event_criterias_db(nomination_event_db: type(NominationEvent)):
    return nomination_event_db.criterias


async def get_nomination_event_criteria_results(
        db: AsyncSession, nomination_event_db: type(NominationEvent)
):
    teams_list = await get_nomination_event_teams_db(db, nomination_event_db)
    teams = {team.id: team for team in teams_list}

    criteria = {criterion.id: criterion for criterion in nomination_event_db.criterias}

    result = await db.execute(
        select(CriteriaTeam)
        .filter(
            and_(
                CriteriaTeam.team_id.in_(teams.keys()),
                CriteriaTeam.criteria_id.in_(criteria.keys()),
            )
        )
    )
    criteria_and_team_relationships = result.scalars().all()

    participants_of_teams = {team_id: [] for team_id in teams.keys()}
    for team_id in teams.keys():
        participants_result = await db.execute(
            select(Participant).where(
                Participant.id.in_(
                    {p.participant_id for p in nomination_event_db.team_participants if p.team_id == team_id}
                )
            )
        )
        participants_of_teams[team_id] = participants_result.scalars().all()

    teams_criteria_scores = {
        team_id: {criterion_id: None for criterion_id in criteria.keys()}
        for team_id in teams.keys()
    }

    for relationship in criteria_and_team_relationships:
        teams_criteria_scores[relationship.team_id][relationship.criteria_id] = relationship.score

    response_data = []
    for team in teams.values():
        response_data.append(
            {
                "team_data": {
                    "team_name": team.name,
                    "team_id": team.id,
                },
                "participants": [
                    {
                        "first_name": participant.first_name,
                        "second_name": participant.second_name,
                        "third_name": participant.third_name,
                    }
                    for participant in participants_of_teams[team.id]
                ],
                "criterias": [
                    CriteriaTeamGetSchema(
                        criteria_id=criterion.id,
                        criteria_name=criterion.name,
                        max_score=criterion.max_score,
                        score=teams_criteria_scores[team.id][criterion.id],
                    )
                    for criterion in criteria.values()
                ],
                "total_score": sum(
                    score if score is not None else 0
                    for score in teams_criteria_scores[team.id].values()
                ),
            }
        )

    return {
        "team_data": sorted(response_data, key=lambda x: x["total_score"], reverse=True)
    }


async def delete_criteria_from_nomination_db(db: AsyncSession, criteria_db: Criteria):
    await db.delete(criteria_db)
    await db.commit()
    await db.refresh(criteria_db)


async def update_criteria_in_db(
    db: AsyncSession, criteria_db: Criteria, criteria: CriteriaCreateSchema
):
    criteria_db.name = criteria.name
    criteria_db.max_score = criteria.max_score
    await db.commit()
    await db.refresh(criteria_db)
