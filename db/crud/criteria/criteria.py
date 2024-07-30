from sqlalchemy.orm import Session

from db.crud.team_nomination_event.team_nomination_event import get_nomination_event_teams_ids_db, \
    get_nomination_event_teams_db
from db.models.nomination_event import NominationEvent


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

    result = {}
    result["data"] = []
    teams_db = get_nomination_event_teams_db(db, nomination_event_db)
    for team_db in teams_db:
        team_criterias_data = {}
        
        result["data"].append({
            "team_name": team_db.name,
            "criterias": [
                {"criteria_name": criteria_db.name, } for criteria_db in team_db.criterias
            ]
        })
        print(team_db.name, [criteria.name for criteria in team_db.criterias])
    for criteria in nomination_event_db.criterias:
        print(criteria.name, [team.name for team in criteria.teams])