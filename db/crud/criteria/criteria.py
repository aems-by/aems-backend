from typing import cast

from sqlalchemy import and_
from sqlalchemy.orm import Session

from db.crud.team_nomination_event.team_nomination_event import (
    get_nomination_event_teams_ids_db,
    get_nomination_event_teams_db,
)
from sqlalchemy import ColumnElement
from db.models.criteria import Criteria
from db.models.criteria_team import CriteriaTeam
from db.models.nomination_event import NominationEvent
from db.models.participant import Participant
from db.models.team import Team
from db.models.team_participant import TeamParticipant
from db.schemas.criteria.criteria_create import CriteriaCreateSchema
from db.schemas.criteria.criteria_get import CriteriaGetSchema
from db.schemas.criteria.criteria_team_get import CriteriaTeamGetSchema


def start_criteria_stage_db(db: Session, nomination_event_db: type(NominationEvent)):
    nomination_event_db.tournament_started = True
    db.add(nomination_event_db)

    teams_db = get_nomination_event_teams_db(db, nomination_event_db)
    for criteria in nomination_event_db.criterias:
        for team_db in teams_db:
            criteria.teams.append(team_db)
            db.add(criteria)
    db.commit()


def check_all_criterias_set_db(db: Session, nomination_event_db: type(NominationEvent)):
    criterias_ids = set(criteria_db.id for criteria_db in nomination_event_db.criterias)
    team_criteria_db = (
        db.query(CriteriaTeam).filter(CriteriaTeam.criteria_id.in_(criterias_ids)).all()
    )
    for team_criteria_db in team_criteria_db:
        if team_criteria_db.score is None:
            return False
    return True


def finish_criteria_stage_db(db: Session, nomination_event_db: type(NominationEvent)):
    nomination_event_db.tournament_started = True
    nomination_event_db.criteria_stage_finished = True
    db.add(nomination_event_db)
    db.commit()


def get_team_criteria_db(db: Session, team_db: type(Team), criteria_db: type(Criteria)):
    return (
        db.query(CriteriaTeam)
        .filter(
            and_(
                CriteriaTeam.team_id == team_db.id,
                CriteriaTeam.criteria_id == criteria_db.id,
            )
        )
        .first()
    )


def set_criteria_result_db(
    db: Session, team_criteria_db: type(CriteriaTeam), score: int
):
    team_criteria_db.score = score
    db.add(team_criteria_db)
    db.commit()


def get_criteria_by_id_db(db: Session, criteria_id: int):
    return (
        db.query(Criteria)
        .filter(cast("ColumnElement[bool]", Criteria.id == criteria_id))
        .first()
    )


def get_nomination_event_criterias_ids_db(nomination_event_db: type(NominationEvent)):
    return set(x.id for x in nomination_event_db.criterias)


def get_nomination_event_criterias_db(nomination_event_db: type(NominationEvent)):
    return nomination_event_db.criterias


def get_nomination_event_criteria_results(
    db: Session, nomination_event_db: type(NominationEvent)
):
    teams_db = get_nomination_event_teams_db(db, nomination_event_db)
    team_id_to_team_db = {}
    for team_db in teams_db:
        team_id_to_team_db[team_db.id] = team_db
    teams_ids = set(x.id for x in teams_db)

    criterias_db = get_nomination_event_criterias_db(nomination_event_db)
    criteria_id_to_criteria_db = {}
    for criteria_db in criterias_db:
        criteria_id_to_criteria_db[criteria_db.id] = criteria_db
    criteria_ids = set(x.id for x in criterias_db)

    criterias_teams_db = (
        db.query(CriteriaTeam)
        .filter(
            and_(
                CriteriaTeam.team_id.in_(teams_ids),
                CriteriaTeam.criteria_id.in_(criteria_ids),
            )
        )
        .all()
    )

    team_to_criteria_team = {}

    for criteria_team_db in criterias_teams_db:

        team_to_criteria_team[team_id_to_team_db[criteria_team_db.team_id]] = (
            team_to_criteria_team.get(team_id_to_team_db[criteria_team_db.team_id], [])
            + [criteria_team_db]
        )

    team_id_to_participant_db = {}
    participant_id_to_participant_db = {}

    participants_ids = [
        team_participant_db.participant_id
        for team_participant_db in nomination_event_db.team_participants
    ]
    participants_db = (
        db.query(Participant).filter(Participant.id.in_(participants_ids)).all()
    )

    for participant_db in participants_db:
        participant_id_to_participant_db[participant_db.id] = participant_db

    for team_participant_db in nomination_event_db.team_participants:
        team_id_to_participant_db[team_participant_db.team_id] = (
            participant_id_to_participant_db[team_participant_db.participant_id]
        )

    team_data = []

    for team_db in team_to_criteria_team:
        team_data.append(
            {
                "team_data": {
                    "team_name": team_db.name,
                    "team_id": team_db.id,
                },
                "participants_data": [
                    {
                        "first_name": participant.first_name,
                        "second_name": participant.second_name,
                        "third_name": participant.third_name,
                    }
                    for participant in participants_db
                    if participant in team_db.participants
                ],
                "criterias": [
                    CriteriaTeamGetSchema(
                        criteria_id=criteria_id_to_criteria_db[
                            criteria_team_db.criteria_id
                        ].id,
                        criteria_name=criteria_id_to_criteria_db[
                            criteria_team_db.criteria_id
                        ].name,
                        max_score=criteria_id_to_criteria_db[
                            criteria_team_db.criteria_id
                        ].max_score,
                        score=criteria_team_db.score,
                    )
                    for criteria_team_db in team_to_criteria_team[team_db]
                ],
            }
        )

    total_data = []

    for item in team_data:
        total_data.append(
            {
                "team_data": item["team_data"],
                "participants": item["participants_data"],
                "criterias": item["criterias"],
                "total_score": sum(
                    [
                        (criteria.score if criteria.score is not None else 0)
                        for criteria in item["criterias"]
                    ]
                ),
            }
        )

    total_data = sorted(total_data, key=lambda x: x["total_score"], reverse=True)

    return {"team_data": total_data}


def delete_criteria_from_nomination_db(db: Session, criteria_db: Criteria):
    db.delete(criteria_db)
    db.commit()


def update_criteria_in_db(
    db: Session, criteria_db: Criteria, criteria: CriteriaCreateSchema
):
    criteria_db.name = criteria.name
    criteria_db.max_score = criteria.max_score
    db.commit()
