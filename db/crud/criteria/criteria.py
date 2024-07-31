from sqlalchemy import and_
from sqlalchemy.orm import Session

from db.crud.team_nomination_event.team_nomination_event import get_nomination_event_teams_ids_db, \
    get_nomination_event_teams_db
from db.models.criteria_team import CriteriaTeam
from db.models.nomination_event import NominationEvent
from db.schemas.criteria.criteria_get import CriteriaGetSchema
from db.schemas.criteria.criteria_team_get import CriteriaTeamGetSchema


def start_criteria_stage_db(db: Session, nomination_event_db: type(NominationEvent)):
    # nomination_event_db.tournament_started = True
    db.add(nomination_event_db)

    teams_db = get_nomination_event_teams_db(db, nomination_event_db)
    for criteria in nomination_event_db.criterias:
        for team_db in teams_db:
            criteria.teams.append(team_db)
            db.add(criteria)
    db.commit()


def finish_criteria_stage_db(db: Session, nomination_event_db: type(NominationEvent)):
    pass


def get_nomination_event_criterias_ids_db(nomination_event_db: type(NominationEvent)):
    return set(x.id for x in nomination_event_db.criterias)


def get_nomination_event_criterias_db(nomination_event_db: type(NominationEvent)):
    return nomination_event_db.criterias


def get_nomination_event_criteria_results(db: Session, nomination_event_db: type(NominationEvent)):
    # {
    #     "data": [{
    #         team_name: "test",
    #         criterias: {
    #             {
    #                 criteria_name: "test1",
    #                 score: 123
    #             },
    #             {
    #                 criteria_name: "test2",
    #                 score: 123
    #             }
    #         }
    #     },
#
#     ]
    #     total : {
    #         {
    #             criteria_name: "test1",
    #             total: 123
    #         },
    #         {
    #             criteria_name: "test2",
    #             total: 123
    #         },
    #     }
    # }
    #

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

    criterias_teams_db = db.query(CriteriaTeam).filter(
        and_(
            CriteriaTeam.team_id.in_(teams_ids),
            CriteriaTeam.criteria_id.in_(criteria_ids)
        )).all()

    team_to_criteria_team = {}

    total_data = {}

    for criteria_team_db in criterias_teams_db:

        total_data[criteria_id_to_criteria_db[criteria_team_db.criteria_id].name] =\
            total_data.get(criteria_id_to_criteria_db[criteria_team_db.criteria_id].name, 0) + \
            (criteria_team_db.score if criteria_team_db.score is not None else 0)

        team_to_criteria_team[team_id_to_team_db[criteria_team_db.team_id].name] = \
            team_to_criteria_team.get(team_id_to_team_db[criteria_team_db.team_id], []) +\
            [criteria_team_db]

    team_data = []

    for key in team_to_criteria_team:
        team_data.append(
            {
                "team_name": key,
                "criterias": [CriteriaTeamGetSchema(
                    criteria_id=criteria_id_to_criteria_db[criteria_team_db.criteria_id].id,
                    criteria_name=criteria_id_to_criteria_db[criteria_team_db.criteria_id].name,
                    max_score=criteria_id_to_criteria_db[criteria_team_db.criteria_id].max_score,
                    score=criteria_team_db.score
                ) for criteria_team_db in team_to_criteria_team[key]]
            }
        )

    return {
        "team_data": team_data,
        "total_data": total_data
    }
