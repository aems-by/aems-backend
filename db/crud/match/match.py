from typing import cast

from sqlalchemy.orm import Session
from sqlalchemy import ColumnElement, and_
from db.models.match import Match
from db.models.nomination_event import NominationEvent
from db.models.team import Team
from db.models.user import User
from db.schemas.bracket.bracket_tournament import BracketMatchesSchema
from db.schemas.group_tournament.group_matches import GroupMatchesSchema
from db.schemas.match.bracket_match_schema import BracketMatchSchema
from db.schemas.match.group_match_schema import GroupMatchSchema
from db.schemas.match.set_group_match_result_schema import SetGroupMatchResultSchema
from db.schemas.team.team_get import TeamGetSchema
from db.schemas.team_nomination_event.get_team_with_score import GetTeamWithScoreSchema


def get_match_by_id(db: Session, match_id: int):
    match_db = (
        db.query(Match)
        .filter(cast("ColumnElement[bool]", Match.id == match_id))
        .first()
    )
    return match_db


def get_group_matches_db(nomination_event_db: type(NominationEvent)):
    groups = [
        GroupMatchesSchema(
            group_id=group_db.id,
            matches=[
                GroupMatchSchema(
                    match_id=match_db.id,
                    team1=(
                        TeamGetSchema(id=match_db.team1.id, name=match_db.team1.name)
                        if match_db.team1
                        else None
                    ),
                    team2=(
                        TeamGetSchema(id=match_db.team2.id, name=match_db.team2.name)
                        if match_db.team2
                        else None
                    ),
                    team1_score=match_db.team1_score,
                    team2_score=match_db.team2_score,
                    last_result_creator_email=(
                        match_db.last_result_creator.email
                        if match_db.last_result_creator
                        else None
                    ),
                    match_queue_number=match_db.match_queue_number,
                )
                for match_db in group_db.matches
            ],
        )
        for group_db in nomination_event_db.groups
    ]
    return groups


def get_bracket_matches_db(nomination_event_db: type(NominationEvent)):
    result = BracketMatchesSchema(
        matches=[
            BracketMatchSchema(
                match_id=match.id,
                team1=TeamGetSchema.from_orm(match.team1) if match.team1 else None,
                team1_score=match.team1_score,
                team2=TeamGetSchema.from_orm(match.team2) if match.team2 else None,
                team2_score=match.team2_score,
                winner=TeamGetSchema.from_orm(match.winner) if match.winner else None,
                last_result_creator_email=(
                    match.last_result_creator.email
                    if match.last_result_creator
                    else None
                ),
                next_match_id=match.next_bracket_match_id,
            )
            for match in nomination_event_db.bracket.matches
        ],
        third_place_match=min(nomination_event_db.bracket.matches, key=lambda match: match.id).id + 1
    )

    return result


def set_group_match_result_db(
    db: Session,
    judge_db: type(User),
    match_db: type(Match),
    data: SetGroupMatchResultSchema,
):
    match_db.last_result_creator = judge_db
    match_db.team1_score = data.team1_score
    match_db.team2_score = data.team2_score
    db.add(match_db)
    db.commit()


# покинь надежду всяк судя входящий ибо я писала это в 2 ночи
def get_playoff_results_db(db: Session, nomination_event_db: type(NominationEvent)):
    standings = {}
    current_place = 1

    for match in sorted(nomination_event_db.bracket.matches, key=lambda match: match.id):
        if match.team1_id in standings:
            standings[match.team1_id].score += match.team1_score
        elif match.team1:
            if match.team2_id in standings:
                standings.update({
                    match.team1_id: GetTeamWithScoreSchema(
                    team=TeamGetSchema.from_orm(match.team1),
                    score=match.team1_score,
                    standing=current_place)
                })
                current_place += 1
            else:
                standings.update(__set_static_standings(match, current_place))
                current_place += 2
                continue

        if match.team2_id in standings:
            standings[match.team2_id].score += match.team2_score
        elif match.team2:
            standings.update({
                    match.team2_id: GetTeamWithScoreSchema(
                    team=TeamGetSchema.from_orm(match.team2),
                    score=match.team2_score,
                    standing=current_place)
            })
            current_place += 1
    
    sorted_standings = list(standings.values())
    sorted_standings[5:] = sorted(sorted_standings[5:], key=lambda x: x.score, reverse=True)
    return sorted_standings       


def __get_winner_loser(match):
    return match.winner, match.team1 if match.winner_id != match.team1_id else match.team2


def __set_static_standings(match, start_standing):
    winner, loser = __get_winner_loser(match)
    result = {}
    if winner:
        result.update({
            winner.id: GetTeamWithScoreSchema(
            team=TeamGetSchema.from_orm(winner),
            score=match.team1_score if winner.id == match.team1_id else match.team2_score,
            standing=start_standing)
        })
    
    if loser:
        result.update({        
            loser.id: GetTeamWithScoreSchema(
            team=TeamGetSchema.from_orm(loser),
            score=match.team1_score if winner.id != match.team1_id else match.team2_score,
            standing=start_standing+1)
        })

    return result


def get_third_place_match(db: Session, bracket_id: int):
    match1_db, match2_db = (
        db.query(Match)
        .filter(
            and_(Match.next_bracket_match_id == None, Match.bracket_id == bracket_id)
        )
        .all()
    )

    next_matches_ids = set(
        x[0]
        for x in list(
            filter(
                lambda x: x[0] is not None,
                db.query(Match)
                .filter(Match.bracket_id == bracket_id)
                .with_entities(Match.next_bracket_match_id)
                .all(),
            )
        )
    )
    third_place_match = match1_db if match1_db.id not in next_matches_ids else match2_db
    final_match = match1_db if match1_db.id in next_matches_ids else match2_db

    return third_place_match, final_match


def get_semifinal_matches(db: Session, final_match_id: int, bracket_id: int):
    semifinal_matches = (
        db.query(Match)
        .filter(
            and_(
                Match.bracket_id == bracket_id,
                Match.next_bracket_match_id == final_match_id,
            )
        )
        .all()
    )
    return semifinal_matches


def set_bracket_match_result_db(
    db: Session, judge_db: type(User), match_db: type(Match), winner_team_db: type(Team), team1_score: int, team2_score: int
):
    if match_db.winner == winner_team_db:
        return

    bracket_id = match_db.bracket_id
    third_place_match_db, final_match_db = get_third_place_match(db, bracket_id)
    semifinal_matches = get_semifinal_matches(db, final_match_db.id, bracket_id)

    judgeed_match_db = match_db

    met_teams = set()

    match_db.team1_score = team1_score
    match_db.team2_score = team2_score
    match_db.winner = winner_team_db
    match_db.last_result_creator = judge_db
    db.add(match_db)
    defeated_team = (
        match_db.team1 if match_db.team1 != match_db.winner else match_db.team2
    )

    met_teams.add(match_db.team1)
    met_teams.add(match_db.team2)

    match_db = match_db.next_bracket_match
    if match_db is None:
        db.commit()
        return

    if match_db.team1 == defeated_team or match_db.team1 is None:
        match_db.team1 = winner_team_db
    elif match_db.team2 == defeated_team or match_db.team2 is None:
        match_db.team2 = winner_team_db
    match_db.winner = None
    match_db.last_result_creator = None
    db.add(match_db)

    met_teams.add(match_db.team1)
    met_teams.add(match_db.team2)

    match_db = match_db.next_bracket_match
    while match_db:
        match_db.winner = None
        match_db.last_result_creator = None

        match_db.team1 = None if match_db.team1 in met_teams else match_db.team1
        match_db.team2 = None if match_db.team2 in met_teams else match_db.team2

        met_teams.add(match_db.team1)
        met_teams.add(match_db.team2)

        db.add(match_db)
        match_db = match_db.next_bracket_match

    if judgeed_match_db != final_match_db:

        third_place_match_db.team1 = None
        third_place_match_db.team2 = None
        third_place_match_db.winner = None
        third_place_match_db.last_result_creator = None

        if semifinal_matches[0].winner is not None:
            third_place_match_db.team1 = (
                semifinal_matches[0].team1
                if semifinal_matches[0].team1 != semifinal_matches[0].winner
                else semifinal_matches[0].team2
            )

        if semifinal_matches[1].winner is not None:
            third_place_match_db.team2 = (
                semifinal_matches[1].team1
                if semifinal_matches[1].team1 != semifinal_matches[1].winner
                else semifinal_matches[1].team2
            )

    db.add(third_place_match_db)
    db.commit()


def is_match_related_to_nomination_event_db(
    nomination_event_db: type(NominationEvent), match_db: type(Match)
):
    for group in nomination_event_db.groups:
        if match_db in group.matches:
            return True
    if match_db in nomination_event_db.bracket.matches:
        return True
    return False


def is_prev_match_was_judged_db(
    nomination_event_db: type(NominationEvent), match_db: type(Match)
):
    prev_matches = [
        match
        for match in nomination_event_db.bracket.matches
        if match.next_bracket_match_id == match_db.id
    ]

    if len(prev_matches) == 0:
        return True
    if prev_matches[0].last_result_creator is None and prev_matches[0].winner is None:
        return False
    if prev_matches[1].last_result_creator is None and prev_matches[0].winner is None:
        return False
    return True


def set_zero_score_db(db: Session, matches_db: list[type(Match)]):
    for match_db in matches_db:
        match_db.team1_score = 0
        match_db.team2_score = 0
        match_db.winner_id = match_db.team1_id if match_db.team1_id else match_db.team2_id
        match_db.last_result_creator = None

        next_match = match_db.next_bracket_match

        if next_match.team1_id is None:
            next_match.team1_id = match_db.winner_id
        else:
            next_match.team2_id = match_db.winner_id

        db.add(match_db)

    db.commit()