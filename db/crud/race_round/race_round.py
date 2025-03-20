from datetime import datetime, timezone

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from db.crud.team_nomination_event.team_nomination_event import (
    get_nomination_event_teams_db,
)
from db.models.nomination_event import NominationEvent
from db.models.participant import Participant
from db.models.race_round import RaceRound
from db.models.team import Team
from db.schemas.race_round.race_round_create import RaceRoundSetSchema


async def set_race_round_result_db(
    db: AsyncSession, race_round_db: type(RaceRound), race_round: RaceRoundSetSchema
):
    race_round_db.result = race_round.result
    db.add(race_round_db)
    await db.commit()
    await db.refresh(race_round_db)


async def start_time_stage_db(db: AsyncSession, nomination_event_db: type(NominationEvent)):
    nomination_event_db.tournament_started = True
    db.add(nomination_event_db)

    teams_ids = [_.id for _ in await get_nomination_event_teams_db(db, nomination_event_db)]
    for i in range(nomination_event_db.race_round_amount):
        for team_id in set(teams_ids):
            race_round = RaceRound(
                team_id=team_id,
                nomination_event_id=nomination_event_db.id,
                result=None,
            )
            db.add(race_round)
    await db.commit()


async def finish_time_stage_db(db: AsyncSession, nomination_event_db: type(NominationEvent)):
    nomination_event_db.race_round_stage_finished = True

    nomination_event_db.stage_finished_datetime = datetime.now(timezone.utc).replace(tzinfo=None)

    db.add(nomination_event_db)
    await db.commit()


async def get_race_rounds_full_info_db(
    db: AsyncSession, nomination_event_db: NominationEvent
):
    results = await get_nomination_event_teams_db(db, nomination_event_db)
    teams = {team.id: team for team in results}

    participants_of_teams = {team_id: [] for team_id in teams}
    race_rounds_of_teams = {team_id: [] for team_id in teams}
    TIME_FORMAT = "%M:%S.%f"
    ZERO_TIME = datetime.strptime("0:0.0", TIME_FORMAT)

    participants_query = await db.execute(
        select(Participant)
        .where(Participant.id.in_([p.participant_id for p in nomination_event_db.team_participants]))
    )
    all_participants = {p.id: p for p in participants_query.scalars().all()}

    for p in nomination_event_db.team_participants:
        if p.team_id in teams:
            participants_of_teams[p.team_id].append(all_participants.get(p.participant_id))

    for race in nomination_event_db.race_rounds:
        if race.team_id in teams:
            race_rounds_of_teams[race.team_id].append(race)

    for team_id in race_rounds_of_teams:
        race_rounds_of_teams[team_id].sort(key=lambda x: x.id or 0)

    best_rounds_of_teams_ids = {team_id: None for team_id in teams}
    time_results_of_teams = {
        team_id: {r.id: None for r in race_rounds_of_teams[team_id]} for team_id in teams
    }

    for team_id, race_rounds in race_rounds_of_teams.items():
        valid_time_results = {}
        for race_round in race_rounds:
            if race_round.result:
                parsed_time = datetime.strptime(race_round.result, TIME_FORMAT)
                time_results_of_teams[team_id][race_round.id] = parsed_time
                if parsed_time != ZERO_TIME:
                    valid_time_results[race_round.id] = parsed_time

        if valid_time_results:
            best_round_id = min(valid_time_results, key=valid_time_results.get)
            best_rounds_of_teams_ids[team_id] = best_round_id

    data = []
    for team_id, team in teams.items():
        best_round_id = best_rounds_of_teams_ids[team_id]
        best_round = next((r for r in nomination_event_db.race_rounds if r.id == best_round_id), None)

        data.append(
            {
                "team_data": {"team_name": team.name, "team_id": team.id},
                "participants": [
                    {
                        "first_name": p.first_name,
                        "second_name": p.second_name,
                        "third_name": p.third_name,
                    }
                    for p in participants_of_teams[team_id] if p
                ],
                "attempts": [{"id": r.id, "result": r.result} for r in race_rounds_of_teams[team_id]],
                "best_attempt": {"id": best_round.id, "result": best_round.result} if best_round else None,
            }
        )

    data.sort(
        key=lambda x: datetime.strptime(x["best_attempt"]["result"], TIME_FORMAT)
        if x["best_attempt"] and x["best_attempt"]["result"]
        else datetime.max
    )

    return data
