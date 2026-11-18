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
from db.schemas.match.set_swiss_match_result_schema import SetSwissMatchResultSchema
from db.schemas.nomination_event.nomination_event_type import NominationEventType
from db.schemas.team.team_get import TeamGetSchema
from utils.mappers import team_mapper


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


def set_swiss_match_result_db(
        db: Session,
        judge_db: User,
        match_db: Match,
        data: SetSwissMatchResultSchema,
):
    match_db.last_result_creator = judge_db
    match_db.team1_score = data.team1_score
    match_db.team2_score = data.team2_score

    if data.team1_score > data.team2_score:
        match_db.winner = match_db.team1
    elif data.team2_score > data.team1_score:
        match_db.winner = match_db.team2
    else:
        match_db.winner = None

    db.add(match_db)
    db.commit()


def set_group_match_result_db(
    db: Session,
    judge_db: type(User),
    match_db: type(Match),
    data: SetGroupMatchResultSchema,
    type: NominationEventType,
):
    match_db.last_result_creator = judge_db
    match_db.team1_score = data.team1_score
    match_db.team2_score = data.team2_score

    if type == NominationEventType.group:
        if data.team1_score > data.team2_score:
            match_db.winner = match_db.team1
        elif data.team2_score > data.team1_score:
            match_db.winner = match_db.team2
        else:
            match_db.winner = None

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
                    match.team1_id: team_mapper.to_get_team_with_score(
                        db, match.team1, nomination_event_db, match.team1_score, current_place
                    )
                })
                current_place += 1
            else:
                standings.update(__set_static_standings(db, match, current_place, nomination_event_db))
                current_place += 2
                continue

        if match.team2_id in standings:
            standings[match.team2_id].score += match.team2_score
        elif match.team2:
            standings.update({
                match.team2_id: team_mapper.to_get_team_with_score(
                    db, match.team2, nomination_event_db, match.team2_score, current_place
                )
            })
            current_place += 1

    sorted_standings = list(standings.values())
    sorted_standings[5:] = sorted(sorted_standings[5:], key=lambda x: x.score, reverse=True)
    return sorted_standings


def get_swiss_results_db(db: Session, nomination_event_db: type(NominationEvent)):
    standings = {}

    for match in sorted(nomination_event_db.groups[0].matches, key=lambda match: match.id):
        team1_score, team2_score = __get_match_score(match)

        if match.team1_id not in standings:
            standings[match.team1_id] = team_mapper.to_get_team_with_swiss_criteria(
                db, match.team1, nomination_event_db, 0
            )

        if match.team2_id and match.team2_id not in standings:
            standings[match.team2_id] = team_mapper.to_get_team_with_swiss_criteria(
                db, match.team2, nomination_event_db, 0
            )

        standings[match.team1_id].score += team1_score
        if match.team2_id:
            standings[match.team2_id].score += team2_score

    sorted_standings = list(standings.values())

    for team in sorted_standings:
        team_id = team.team.team.id
        matches = [m for m in nomination_event_db.groups[0].matches if m.team1_id == team_id or m.team2_id == team_id]

        team.point_diff = sum(
            (m.team1_score - m.team2_score) if m.team1_id == team_id and m.team2_id is not None
            else (m.team2_score - m.team1_score) if m.team2_id == team_id
            else m.team1_score
            for m in matches
        )

        team.tiebreak = sum(
            1 if (m.team1_id == team_id and m.team2_id and standings[m.team2_id].score == team.score and m.team1_score > m.team2_score)
            else 1 if (m.team2_id == team_id and m.team1_id and standings[m.team1_id].score == team.score and m.team2_score > m.team1_score)
            else 0
            for m in matches
        )

        buchholz_scores = [
            standings[m.team1_id].score if m.team2_id == team_id and m.team1_id
            else standings[m.team2_id].score if m.team1_id == team_id and m.team2_id
            else 0
            for m in matches
        ]
        if len(buchholz_scores) > 2:
            team.buchholz = sum(buchholz_scores) - max(buchholz_scores) - min(buchholz_scores)
        else:
            team.buchholz = sum(buchholz_scores)

    sorted_standings = sorted(
        sorted_standings,
        key=lambda x: (x.score, x.tiebreak, x.point_diff, x.buchholz),
        reverse=True
    )

    for i, team in enumerate(sorted_standings, start=1):
        team.standing = i

    return sorted_standings


def save_swiss_round_to_db(db: Session, next_round_matches, valid_pairs, bye_team_id, has_bye):
    match_index = 0
    used_teams = set()

    for team1, team2 in valid_pairs:
        if match_index >= len(next_round_matches):
            break
        match = next_round_matches[match_index]
        match.team1 = db.query(Team).get(team1)
        match.team2 = db.query(Team).get(team2) if team2 else None
        used_teams.add(team1)
        if team2:
            used_teams.add(team2)
        match_index += 1

    if has_bye and bye_team_id and match_index < len(next_round_matches):
        bye_match = next_round_matches[match_index]
        bye_match.team1 = db.query(Team).get(bye_team_id)
        bye_match.team2 = None
        bye_match.winner_id = bye_team_id

    db.commit()


def __get_match_score(match):
    if match.team2_id is None:
        return 1, 0 if match.team1_score is not None else (0, 0)

    if match.team1_score is None or match.team2_score is None:
        return 0, 0

    if match.team1_score > match.team2_score:
        return 1, 0
    elif match.team1_score < match.team2_score:
        return 0, 1
    else:
        return 0.5, 0.5


def __get_winner_loser(match):
    return match.winner, match.team1 if match.winner_id != match.team1_id else match.team2


def __set_static_standings(db, match, start_standing, nomination_event_db):
    winner, loser = __get_winner_loser(match)
    result = {}
    if winner:
        score = match.team1_score if winner.id == match.team1_id else match.team2_score
        result.update({
            winner.id: team_mapper.to_get_team_with_score(
                db, winner, nomination_event_db, score, start_standing
            )
        })

    if loser:
        score = match.team1_score if winner.id != match.team1_id else match.team2_score
        result.update({
            loser.id: team_mapper.to_get_team_with_score(
                db, loser, nomination_event_db, score, start_standing + 1
            )
        })

    return result


def __set_static_group_standings(db, match, start_standing, nomination_event_db):
    winner, loser = __get_winner_loser(match)
    result = {}
    if winner:
        score = match.team1_score if winner.id == match.team1_id else match.team2_score
        result.update({
            winner.id: team_mapper.to_get_team_with_score_and_points(
                db, winner, nomination_event_db, score, start_standing
            )
        })

    if loser:
        score = match.team1_score if winner.id != match.team1_id else match.team2_score
        result.update({
            loser.id: team_mapper.to_get_team_with_score_and_points(
                db, loser, nomination_event_db, score, start_standing + 1
            )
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
        # победитель не изменился — обновляем только счёт и судью,
        # продвижение по сетке уже выполнено при первом судействе
        match_db.team1_score = team1_score
        match_db.team2_score = team2_score
        match_db.last_result_creator = judge_db
        db.add(match_db)
        db.commit()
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
    # все предыдущие матчи (обычно два полуфинала) должны быть судействены
    for prev_match in prev_matches:
        if prev_match.last_result_creator is None and prev_match.winner is None:
            return False
    return True


def set_zero_score_db(db: Session, matches_db: list[type(Match)]):
    for match_db in matches_db:
        match_db.team1_score = 0
        match_db.team2_score = 0
        match_db.winner_id = match_db.team1_id if match_db.team1_id else match_db.team2_id
        match_db.last_result_creator = None

        next_match = match_db.next_bracket_match

        # матчи-проходы (bye) в первом круге могут не иметь пары в следующем круге
        if next_match is not None:
            if next_match.team1_id is None:
                next_match.team1_id = match_db.winner_id
            else:
                next_match.team2_id = match_db.winner_id
            db.add(next_match)

        db.add(match_db)

    db.commit()


def get_group_results_db(db: Session, nomination_event_db: type(NominationEvent)):
    standings = {}
    current_place = 1

    for group in nomination_event_db.groups:
        for match in sorted(group.matches, key=lambda match: match.id):
            if match.team1_id in standings:
                if standings[match.team1_id].points is None:
                    standings[match.team1_id].points = 0
                standings[match.team1_id].score += match.team1_score
                if match.team1_score > match.team2_score:
                    standings[match.team1_id].points += 3
                elif match.team1_score == match.team2_score:
                    standings[match.team1_id].points += 1
            elif match.team1:
                if match.team2_id in standings:
                    standings.update({
                        match.team1_id: team_mapper.to_get_team_with_score_and_points(
                            db, match.team1, nomination_event_db, match.team1_score, current_place
                        )
                    })
                    standings[match.team1_id].points = 0
                    if match.team1_score > match.team2_score:
                        standings[match.team1_id].points += 3
                    elif match.team1_score == match.team2_score:
                        standings[match.team1_id].points += 1
                    standings[match.team1_id].standing = current_place
                    current_place += 1
                else:
                    standings.update(__set_static_group_standings(db, match, current_place, nomination_event_db))
                    standings[match.team1_id].points = 0
                    standings[match.team1_id].standing = current_place
                    current_place += 2
                    continue

            if match.team2_id in standings:
                if standings[match.team2_id].points is None:
                    standings[match.team2_id].points = 0
                standings[match.team2_id].score += match.team2_score
                if match.team2_score > match.team1_score:
                    standings[match.team2_id].points += 3
                elif match.team2_score == match.team1_score:
                    standings[match.team2_id].points += 1
            elif match.team2:
                standings.update({
                    match.team2_id: team_mapper.to_get_team_with_score_and_points(
                        db, match.team2, nomination_event_db, match.team2_score, current_place
                    )
                })
                standings[match.team2_id].points = 0
                standings[match.team2_id].standing = current_place
                if match.team2_score > match.team1_score:
                    standings[match.team2_id].points += 3
                elif match.team2_score == match.team1_score:
                    standings[match.team2_id].points += 1
                current_place += 1

    sorted_standings = sorted(standings.values(), key=lambda x: (x.points, x.score), reverse=True)

    for index, team in enumerate(sorted_standings):
        team.standing = index + 1

    return sorted_standings

