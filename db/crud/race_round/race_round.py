from datetime import datetime, timezone
from zoneinfo import ZoneInfo

from sqlalchemy.orm import Session

from db.crud.team_nomination_event.team_nomination_event import (
    get_nomination_event_teams_db,
)
from db.models.nomination_event import NominationEvent
from db.models.participant import Participant
from db.models.race_round import RaceRound
from db.models.team import Team
from db.schemas.race_round.race_round_create import RaceRoundSetSchema
from db.schemas.race_round.race_round_result import RaceRoundResultSchema


def set_race_round_result_db(
    db: Session, race_round_db: type(RaceRound), race_round: RaceRoundSetSchema
):
    race_round_db.result = race_round.result
    db.add(race_round_db)
    db.commit()


def start_time_stage_db(db: Session, nomination_event_db: type(NominationEvent)):
    nomination_event_db.tournament_started = True
    db.add(nomination_event_db)

    teams_ids = [_.id for _ in get_nomination_event_teams_db(db, nomination_event_db)]
    for i in range(nomination_event_db.race_round_amount):
        for team_id in set(teams_ids):
            race_round = RaceRound(
                team_id=team_id,
                nomination_event_id=nomination_event_db.id,
                result=None,
            )
            db.add(race_round)
    db.commit()


def finish_time_stage_db(db: Session, nomination_event_db: type(NominationEvent)):
    nomination_event_db.race_round_stage_finished = True

    nomination_event_db.stage_finished_datetime = datetime.now(ZoneInfo("Europe/Moscow"))

    db.add(nomination_event_db)
    db.commit()


def get_race_rounds_full_info_db(
    db: Session, nomination_event_db: type(NominationEvent)
):
    teams = {
        team.id: team for team in get_nomination_event_teams_db(db, nomination_event_db)
    }

    participants_of_teams = {team_id: [] for team_id in teams.keys()}
    race_rounds_of_teams = {team_id: [] for team_id in teams.keys()}
    TIME_FORMAT = "%M:%S.%f"
    ZERO_TIME = datetime.strptime("0:0.0", TIME_FORMAT)

    for team in teams.values():
        for _ in nomination_event_db.team_participants:
            if _.team_id == team.id:
                participants_of_teams[team.id].append(
                    db.query(Participant)
                    .filter(Participant.id == _.participant_id)
                    .first()
                )

        for _ in nomination_event_db.race_rounds:
            if _.team_id == team.id:
                race_rounds_of_teams[team.id].append(_)

        race_rounds_of_teams[team.id] = sorted(
            race_rounds_of_teams[team.id], key=lambda x: x.id
        )

    best_rounds_of_teams_ids = {team_id: None for team_id in teams.keys()}
    time_results_of_teams = {
        team_id: {_.id: None for _ in race_rounds_of_teams[team_id]}
        for team_id in teams.keys()
    }

    for team in teams.values():
        for race_round in race_rounds_of_teams[team.id]:
            if race_round.result:
                try:
                    time_results_of_teams[team.id][race_round.id] = datetime.strptime(
                        race_round.result, TIME_FORMAT
                    )
                except Exception as e:
                    print(e)

        valid_time_results = {
            _.id: time_results_of_teams[team.id][_.id]
            for _ in race_rounds_of_teams[team.id]
            if time_results_of_teams[team.id][_.id] is not None
        }


        valid_time_results = {
            id: valid_time_results[id]
            for id in valid_time_results.keys()
            if valid_time_results[id] != ZERO_TIME
        }

        if valid_time_results:
            best_result = min(valid_time_results.values())
            for id, time_result in time_results_of_teams[team.id].items():
                if time_result == best_result:
                    best_rounds_of_teams_ids[team.id] = id

    print(best_rounds_of_teams_ids)

    data = []
    for team in teams.values():
        best_round_id = best_rounds_of_teams_ids[team.id]
        best_round = None
        for round in nomination_event_db.race_rounds:
            if round.id == best_round_id:
                best_round = round
                break

        data.append(
            {
                "team_data": {"team_name": team.name, "team_id": team.id},
                "participants": [
                    {
                        "first_name": participant.first_name,
                        "second_name": participant.second_name,
                        "third_name": participant.third_name,
                    }
                    for participant in participants_of_teams[team.id]
                ],
                "attempts": [
                    {"id": attempt.id, "result": attempt.result}
                    for attempt in race_rounds_of_teams[team.id]
                ],
                "best_attempt": (
                    {"id": best_round.id, "result": best_round.result}
                    if best_round
                    else None
                ),
            }
        )

    
    data.sort(key=lambda x: datetime.strptime(x['best_attempt']['result'], TIME_FORMAT) if x['best_attempt'] and x["best_attempt"]['result'] else datetime.max)

    return data
