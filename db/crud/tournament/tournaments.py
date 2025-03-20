import math
from datetime import datetime, timezone

from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from db.crud.general import round_robin, create_swiss_round
from db.crud.match.match import set_zero_score_db
from db.models.bracket import Bracket
from db.models.group import Group
from db.models.match import Match
from db.models.nomination_event import NominationEvent
from db.models.team import Team
from db.schemas.group_tournament.get_groups_of_tournament import (
    GetGroupsOfTournamentSchema,
)
from db.schemas.group_tournament.group import GroupSchema
from db.schemas.team.team import TeamSchema
from db.schemas.team.team_get import TeamGetSchema


async def start_group_stage_db(
    db: AsyncSession, nomination_event_db: type(NominationEvent), group_count: int
):
    nomination_event_db.tournament_started = True
    team_ids = set(
        team_participant_db.team_id
        for team_participant_db in nomination_event_db.team_participants
    )
    result = await db.execute(select(Team).filter(Team.id.in_(team_ids)))
    teams_db = result.scalars().all()
    groups = [Group() for i in range(group_count)]
    index = 0
    while teams_db:
        groups[index % group_count].teams.append(teams_db.pop(0))
        index += 1

    for group in groups:
        matches_data = round_robin(group.teams.copy())
        for i, match_data in enumerate(matches_data):
            winner = None
            if match_data[0] is None and match_data[1] is not None:
                winner = match_data[1]
            if match_data[1] is None and match_data[0] is not None:
                winner = match_data[0]
            match_db = Match(
                match_queue_number=i + 1,
                team1=match_data[0],
                team2=match_data[1],
                winner=winner,
            )
            group.matches.append(match_db)
            db.add(match_db)
        db.add(group)
    nomination_event_db.groups.extend(groups)
    db.add(nomination_event_db)
    await db.commit()


def get_count_of_participants_of_tournament_db(
    nomination_event_db: type(NominationEvent),
):
    count = len(nomination_event_db.team_participants)
    return count


def get_groups_of_tournament_db(nomination_event_db: type(NominationEvent)):
    result = GetGroupsOfTournamentSchema(
        groups=[
            GroupSchema(
                id=group_db.id,
                teams=[
                    TeamGetSchema(
                        id=team_db.id,
                        name=team_db.name,
                    )
                    for team_db in group_db.teams
                ],
            )
            for group_db in nomination_event_db.groups
        ]
    )
    return result


def is_all_matches_finished_db(nomination_event_db: type(NominationEvent)):
    for group in nomination_event_db.groups:
        for match in group.matches:
            if (
                match.last_result_creator is None
                and match.team1 is not None
                and match.team2 is not None
            ):
                return False
    if nomination_event_db.bracket:
        for match in nomination_event_db.bracket.matches:
            if match.last_result_creator is None:
                return False
    return True


def is_all_group_matches_finished_db(nomination_event_db: type(NominationEvent)):
    for group in nomination_event_db.groups:
        for match in group.matches:
            if (
                match.last_result_creator is None
                and match.team1 is not None
                and match.team2 is not None
            ):
                return False
    return True


def is_all_bracket_matches_finished_db(nomination_event_db: type(NominationEvent)):
    matches = nomination_event_db.bracket.matches if nomination_event_db.bracket else []
    
    if len(matches) > 2:
        return all(match.winner is not None for match in matches)
    
    return any(match.last_result_creator or match.winner for match in matches)


async def finish_group_stage_db(db: AsyncSession, nomination_event_db: type(NominationEvent)):
    nomination_event_db.tournament_started = True
    nomination_event_db.group_stage_finished = True

    nomination_event_db.group_stage_finished_datetime = datetime.now(timezone.utc).replace(tzinfo=None)

    db.add(nomination_event_db)
    await db.commit()


async def finish_play_off_stage_db(db: AsyncSession, nomination_event_db: type(NominationEvent)):
    nomination_event_db.tournament_started = True
    nomination_event_db.play_off_stage_finished = True

    nomination_event_db.stage_finished_datetime = datetime.now(timezone.utc).replace(tzinfo=None)

    db.add(nomination_event_db)
    await db.commit()


async def finish_swiss_stage_db(db: AsyncSession, nomination_event_db: type(NominationEvent)):
    nomination_event_db.tournament_started = True
    nomination_event_db.group_stage_finished = True

    nomination_event_db.group_stage_finished_datetime = datetime.now(timezone.utc).replace(tzinfo=None)

    db.add(nomination_event_db)
    await db.commit()


async def start_play_off_tournament_db(
    db: AsyncSession, nomination_event_db: type(NominationEvent), teams: list[TeamSchema]
):
    team_score = {}
    for group in nomination_event_db.groups:
        for match in group.matches:
            if match.team1:
                team_score[match.team1.id] = (
                    team_score.get(match.team1.id, 0) + match.team1_score
                )
            if match.team2:
                team_score[match.team2.id] = (
                    team_score.get(match.team2.id, 0) + match.team2_score
                )

    received_team_ids = set([team.id for team in teams])
    teams_to_create_matches = sorted(
        [(k, team_score[k]) for k in team_score.keys() if k in received_team_ids],
        key=lambda item: item[1],
        reverse=True,
    )

    team_count = 2
    while team_count < len(teams):
        team_count *= 2
    while team_count > len(teams_to_create_matches):
        teams_to_create_matches.append((None, 0))

    teams_ids = [team[0] for team in teams_to_create_matches]
    result = await db.execute(select(Team).filter(Team.id.in_(teams_ids)))
    teams_db = result.scalars().all()
    team_id_entity = {team_db.id: team_db for team_db in teams_db}
    matches = []
    last = len(teams_to_create_matches) - 1
    first = 0
    
    bracket_db = Bracket()
    nomination_event_db.bracket = bracket_db
    bracket_db.nomination_event = nomination_event_db
    db.add(bracket_db)
    db.add(nomination_event_db)
    await db.commit()

    empty_matches = []

    while last > first:

        team1_id = teams_to_create_matches[first][0]
        team2_id = teams_to_create_matches[last][0]

        match_db = Match(
            team1_id=team1_id if team1_id is not None else None,
            team2_id=team2_id if team2_id is not None else None,
        )
        
        match_db.bracket = bracket_db
        match_db.team1 = team_id_entity[team1_id] if team1_id is not None else None
        match_db.team2 = team_id_entity[team2_id] if team2_id is not None else None

        if (team1_id is None) != (team2_id is None):
            empty_matches.append(match_db)

        matches.append(match_db)
        db.add(match_db)
        last -= 1
        first += 1

    while len(matches) > 1:
        tmp_matches = []
        for i in range(0, len(matches), 2):
            match_db = Match()
            matches[i].next_bracket_match = match_db
            matches[i + 1].next_bracket_match = match_db

            match_db.bracket = bracket_db
            db.add(match_db)

            tmp_matches.append(match_db)
        matches = tmp_matches.copy()

    match_db = Match()
    match_db.next_bracket_match = None
    match_db.bracket = bracket_db

    db.add(match_db)
    db.add(bracket_db)
    db.add(nomination_event_db)
    await db.commit()

    await db.refresh(nomination_event_db)
    await db.refresh(bracket_db)
    await db.refresh(match_db)

    await set_zero_score_db(db, empty_matches)


async def start_swiss_stage_db(
    db: AsyncSession, nomination_event_db: type(NominationEvent), rounds_count: int
):
    nomination_event_db.tournament_started = True
    team_ids = set(
        team_participant_db.team_id
        for team_participant_db in nomination_event_db.team_participants
    )
    result = await db.execute(select(Team).filter(Team.id.in_(team_ids)))
    teams_db: list[Team] = list(result.scalars().all())

    swiss_group = Group()
    swiss_group.teams.extend(teams_db)

    matches_per_round = math.ceil(len(teams_db) / 2)

    match_queue_number = 1

    first_round_matches = create_swiss_round(teams_db)
    for team1, team2 in first_round_matches:
        match_db = Match(
            match_queue_number=match_queue_number,
            team1=team1,
            team2=team2,
            winner=None,
        )
        swiss_group.matches.append(match_db)
        db.add(match_db)
        match_queue_number += 1

    if len(teams_db) % 2 != 0:
        match_db = Match(
            match_queue_number=match_queue_number,
            team1=teams_db[-1],
            team2=None,
            winner=teams_db[-1],
        )
        swiss_group.matches.append(match_db)
        db.add(match_db)
        match_queue_number += 1

    for round_num in range(2, rounds_count + 1):
        for _ in range(matches_per_round):
            match_db = Match(
                match_queue_number=match_queue_number,
                team1=None,
                team2=None,
                winner=None,
            )
            swiss_group.matches.append(match_db)
            db.add(match_db)
            match_queue_number += 1

    nomination_event_db.groups.append(swiss_group)
    db.add(swiss_group)
    db.add(nomination_event_db)
    await db.commit()
