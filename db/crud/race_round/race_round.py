from datetime import datetime
from sqlalchemy.orm import Session

from db.crud.team_nomination_event.team_nomination_event import (
    get_nomination_event_teams_ids_db,
    get_nomination_event_teams_db,
)
from db.models.nomination_event import NominationEvent
from db.models.participant import Participant
from db.models.race_round import RaceRound
from db.schemas.race_round.race_round_create import RaceRoundSetSchema
from db.schemas.race_round.race_round_result import RaceRoundResultSchema


def get_race_rounds_db(nomination_event_db: type(NominationEvent)):
    return nomination_event_db.race_rounds


def set_race_round_result_db(
    db: Session, race_round_db: type(RaceRound), race_round: RaceRoundSetSchema
):
    race_round_db.result = race_round.result
    db.add(race_round_db)
    db.commit()


def start_time_stage_db(db: Session, nomination_event_db: type(NominationEvent)):
    nomination_event_db.tournament_started = True
    db.add(nomination_event_db)

    teams_ids = get_nomination_event_teams_ids_db(db, nomination_event_db)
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
    db.add(nomination_event_db)
    db.commit()


def get_race_rounds_full_info_db(
    db: Session, nomination_event_db: type(NominationEvent)
):
    teams_db = get_nomination_event_teams_db(db, nomination_event_db)
    team_id_to_team_db = {}
    for team_db in teams_db:
        team_id_to_team_db[team_db.id] = team_db

    team_name_to_participant_db = {}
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
        team_name_to_participant_db[
            team_id_to_team_db[team_participant_db.team_id].name
        ] = participant_id_to_participant_db[team_participant_db.participant_id]

    race_rounds_db = get_race_rounds_db(nomination_event_db)
    result = {}
    for race_round_db in race_rounds_db:
        result[race_round_db.team.name] = result.get(race_round_db.team.name, {})
        result[race_round_db.team.name]["race_rounds"] = result[
            race_round_db.team.name
        ].get("race_rounds", []) + [
            RaceRoundResultSchema(
                id=race_round_db.id,
                result=race_round_db.result if race_round_db.result else None,
            )
        ]

    data = []
    date_format = "%M:%S.%f"
    zero_time = datetime.strptime("0:0.0", date_format)

    for team_db in teams_db:
        best_attempt = min(
            result.get(team_db.name)["race_rounds"],
            key=lambda r: (
                parsed_result
                if r.result
                and (parsed_result := datetime.strptime(r.result, date_format))
                > zero_time
                else datetime.max
            ),
        )

        if best_attempt.result is None:
            best_attempt = None

        data.append(
            {
                "team_data": {
                    "team_name": team_db.name,
                    "team_id": team_db.id,
                },
                "participants": [
                    {
                        "first_name": participant.first_name,
                        "second_name": participant.second_name,
                        "third_name": participant.third_name,
                    }
                    for participant in participants_db
                    if participant in team_db.participants
                ],
                "attempts": sorted(
                    result.get(team_db.name)["race_rounds"], key=lambda x: x.id
                ),
                "best_attempt": best_attempt,
            }
        )

    return data
