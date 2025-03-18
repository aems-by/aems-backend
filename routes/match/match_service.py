import random

from sqlalchemy.ext.asyncio import AsyncSession

from db.schemas.match.set_swiss_match_result_schema import SetSwissMatchResultSchema
from db.schemas.nomination_event.group_nomination_event import GroupNominationEventSchema
from db.schemas.nomination_event.nomination_event import NominationEventSchema
from db.schemas.nomination_event.nomination_event_type import NominationEventType
from db.schemas.nomination_event.swiss_nomination_event import SwissNominationEventSchema
from db.schemas.tournament.olympic_tournament_status import OlympicTournamentStatus
from starlette.responses import Response

from db.models.nomination_event import NominationEvent
from db.models.user import User
from db.schemas.match.set_bracket_match_result_schema import SetBracketMatchResultSchema
from db.schemas.match.set_group_match_result_schema import SetGroupMatchResultSchema
from db.schemas.nomination_event.olympyc_nomination_event import (
    OlympicNominationEventSchema,
)
from managers.event import EventManager
from managers.match import MatchManager
from managers.nomination import NominationManager
from managers.nomination_event import NominationEventManager
from managers.team import TeamManager
from managers.token import TokenManager
from managers.tournament import TournamentManager
from utils.retriever_util import Retriever
from utils.validation_util import Validator


class MatchService:
    __db: AsyncSession

    def __init__(self, db: AsyncSession):
        self.__db = db

        self.__event_manager = EventManager(db)
        self.__nomination_manager = NominationManager(db)
        self.__nomination_event_manager = NominationEventManager(db)
        self.__token_manager = TokenManager(db)
        self.__match_manager = MatchManager(db)
        self.__team_manager = TeamManager(db)
        self.__tournament_manger = TournamentManager(db)
        self.__event_manger = EventManager(db)

        self.__validator = Validator(db)
        self.__retriever = Retriever(db)

        self.__match_result_set_message = "match result set"

    async def set_swiss_match_result(
        self, response: Response, token: str, data: SetSwissMatchResultSchema
    ):
        decoded_token, user_db, event_db, nomination_db, nomination_event_db = (
            await self.__retriever.get_decoded_token_user_nomination_event_nomination_event(
                response, token, data.nomination_event.to_nomination_event_schema()
            )
        )
        await self.__set_swiss_match_result(data, nomination_event_db, user_db)
        return {"message": self.__match_result_set_message}

    async def set_swiss_match_result_in_bulk(
        self, response: Response, token: str, data: list[SetSwissMatchResultSchema]
    ):
        decoded_token, user_db, event_db, nomination_db, nomination_event_db = (
            await self.__retriever.get_decoded_token_user_nomination_event_nomination_event(
                response, token, data[0].nomination_event.to_nomination_event_schema()
            )
        )

        for group_match in data:
            await self.__db.refresh(nomination_event_db)
            await self.__set_swiss_match_result(group_match, nomination_event_db, user_db)

        return {"message": self.__match_result_set_message}

    async def set_group_match_result(
        self, response: Response, token: str, data: SetGroupMatchResultSchema
    ):
        specific_nomination_event = self.__tournament_manger.raise_exception_if_nomination_type_wrong_or_get_nomination_schema(data.nomination_event)
        decoded_token, user_db, event_db, nomination_db, nomination_event_db = (
            await self.__retriever.get_decoded_token_user_nomination_event_nomination_event(
                response, token, specific_nomination_event.to_nomination_event_schema()
            )
        )
        await self.__set_group_match_result(data, nomination_event_db, user_db)
        return {"message": self.__match_result_set_message}

    async def set_group_match_result_in_bulk(
        self, response: Response, token: str, data: list[SetGroupMatchResultSchema]
    ):
        specific_nomination_event = self.__tournament_manger.raise_exception_if_nomination_type_wrong_or_get_nomination_schema(data[0].nomination_event)

        for group_match in data:
            decoded_token, user_db, event_db, nomination_db, nomination_event_db = (
                await self.__retriever.get_decoded_token_user_nomination_event_nomination_event(
                    response, token, specific_nomination_event.to_nomination_event_schema()
                )
            )

            await self.__set_group_match_result(group_match, nomination_event_db, user_db)

        return {"message": self.__match_result_set_message}

    async def set_bracket_match_result(
        self, response: Response, token: str, data: SetBracketMatchResultSchema
    ):
        decoded_token, user_db, event_db, nomination_db, nomination_event_db = (
            await self.__retriever.get_decoded_token_user_nomination_event_nomination_event(
                response, token, data.nomination_event.to_nomination_event_schema()
            )
        )
        await self.__set_bracket_match_result(data, nomination_event_db, user_db)
        return {"message": self.__match_result_set_message}

    async def set_bracket_match_result_in_bulk(
        self, response: Response, token: str, data: list[SetBracketMatchResultSchema]
    ):
        for bracket_match in data:
            decoded_token, user_db, event_db, nomination_db, nomination_event_db = (
                await self.__retriever.get_decoded_token_user_nomination_event_nomination_event(
                    response, token, data[0].nomination_event.to_nomination_event_schema()
                )
            )

            await self.__set_bracket_match_result(bracket_match, nomination_event_db, user_db)

        return {"message": self.__match_result_set_message}

    async def get_group_matches(
        self,
        nomination_event: NominationEventSchema,
    ):
        event_db = await self.__event_manger.get_by_id_or_raise_if_not_found(
            nomination_event.event_id
        )
        nomination_db = (
            await self.__nomination_manager.get_by_id_or_raise_exception_if_not_found(
                nomination_event.nomination_id
            )
        )
        nomination_event_db = (
            await self.__nomination_event_manager.get_nomination_event_or_raise_if_not_found(
                nomination_db, event_db, nomination_event.type
            )
        )
        return await self.__match_manager.get_group_matches(nomination_event_db)

    async def get_bracket_matches(
        self,
        nomination_event: OlympicNominationEventSchema,
    ):
        event_db = await  self.__event_manger.get_by_id_or_raise_if_not_found(
            nomination_event.event_id
        )
        nomination_db = (
            await self.__nomination_manager.get_by_id_or_raise_exception_if_not_found(
                nomination_event.nomination_id
            )
        )
        nomination_event_db = (
            await self.__nomination_event_manager.get_nomination_event_or_raise_if_not_found(
                nomination_db, event_db, NominationEventType.olympic
            )
        )

        self.__tournament_manger.raise_exception_if_play_off_stage_not_started(
            nomination_event_db
        )

        return await self.__match_manager.get_bracket_matches(nomination_event_db)

    async def get_swiss_matches(
        self,
        nomination_event: SwissNominationEventSchema,
    ):
        event_db = await self.__event_manger.get_by_id_or_raise_if_not_found(
            nomination_event.event_id
        )
        nomination_db = (
            await self.__nomination_manager.get_by_id_or_raise_exception_if_not_found(
                nomination_event.nomination_id
            )
        )
        nomination_event_db = (
            await self.__nomination_event_manager.get_nomination_event_or_raise_if_not_found(
                nomination_db, event_db, NominationEventType.swiss
            )
        )
        return await self.__match_manager.get_group_matches(nomination_event_db)

    async def get_tournament_status(self, nomination_event: OlympicNominationEventSchema):
        nomination_db = await self.__nomination_manager.get_by_id_or_raise_exception_if_not_found(nomination_event.nomination_id)
        event_db = await self.__event_manager.get_by_id_or_raise_if_not_found(nomination_event.event_id)

        nomination_event_db = await self.__nomination_event_manager.get_nomination_event_or_raise_if_not_found(
            nomination_db, event_db, NominationEventType.olympic
        )
        return OlympicTournamentStatus.from_orm(nomination_event_db)

    async def get_playoff_results(self, nomination_event: OlympicNominationEventSchema):
        nomination_event_schema = nomination_event.to_nomination_event_schema()
        retriever = Retriever(self.__db)
        nomination_event_data = await retriever.get_event_nomination_nomination_event(nomination_event_schema)
        nomination_event_db = nomination_event_data[2]

        return await self.__match_manager.get_playoff_results(nomination_event_db)

    async def get_swiss_results(self, nomination_event: SwissNominationEventSchema):
        nomination_event_schema = nomination_event.to_nomination_event_schema()
        retriever = Retriever(self.__db)
        nomination_event_data = await retriever.get_event_nomination_nomination_event(nomination_event_schema)
        nomination_event_db = nomination_event_data[2]

        return await self.__match_manager.get_swiss_results(nomination_event_db)

    async def get_group_results(self, nomination_event: GroupNominationEventSchema):
        nomination_event_schema = nomination_event.to_nomination_event_schema()
        retriever = Retriever(self.__db)
        nomination_event_data = await retriever.get_event_nomination_nomination_event(nomination_event_schema)
        nomination_event_db = nomination_event_data[2]

        return await self.__match_manager.get_group_results(nomination_event_db)

    async def __set_swiss_match_result(
        self,
        data: SetSwissMatchResultSchema,
        nomination_event_db: NominationEvent,
        user_db: User,
    ):
        match_db = await self.__match_manager.get_group_match_or_raise_if_not_found(
            data.match_id
        )
        self.__match_manager.raise_exception_if_match_not_related_to_nomination_event(
            nomination_event_db, match_db
        )

        time_since_finish = self.__nomination_event_manager.get_adjusted_time_difference(nomination_event_db.group_stage_finished_datetime)
        self.__nomination_event_manager.raise_exception_if_group_stage_datetime_finished(
            nomination_event_db, time_since_finish
        )

        await self.__match_manager.set_swiss_match_result(user_db, match_db, data)
        await self.__db.refresh(nomination_event_db)
        await self.__check_and_update_round(nomination_event_db)

    async def __check_and_update_round(self, nomination_event_db: NominationEvent):
        swiss_group = nomination_event_db.groups[0]
        swiss_group.matches = sorted(swiss_group.matches, key=lambda match: match.id)

        all_matches = swiss_group.matches
        team_count = len(swiss_group.teams)
        matches_per_round = (team_count + 1) // 2

        total_rounds = len(all_matches) // matches_per_round if all_matches else 0
        completed_matches = sum(
            1 for m in all_matches if m.last_result_creator_id is not None or
            (m.team1_id is not None and m.team2_id is None and m.winner_id is not None)
        )

        current_round = (completed_matches - 1) // matches_per_round + 1 if completed_matches > 0 else 0

        if completed_matches > 0 and completed_matches % matches_per_round == 0 and current_round < total_rounds:
            await self.__update_next_round(swiss_group, current_round, matches_per_round)
        if completed_matches == len(all_matches) and completed_matches > 0:
            pass

    async def __update_next_round(self, swiss_group, current_round: int, matches_per_round: int):
        standings = self.__calculate_standings(swiss_group, current_round, matches_per_round)

        next_round_start = current_round * matches_per_round
        next_round_matches = swiss_group.matches[next_round_start:next_round_start + matches_per_round]

        sorted_teams = sorted(standings.items(), key=lambda x: x[1], reverse=True)
        team_ids = [team_id for team_id, _ in sorted_teams]
        used_teams = set()

        has_bye = len(swiss_group.teams) % 2 == 1
        bye_team_id = None

        if has_bye:
            bye_team_id = self.__select_bye_team(swiss_group, standings, current_round, matches_per_round)
            if bye_team_id:
                used_teams.add(bye_team_id)

        valid_pairs = self.__find_valid_pairing(team_ids, standings, swiss_group, current_round, matches_per_round,
                                                used_teams)

        expected_pairs = (len(swiss_group.teams) - has_bye) // 2
        if len(next_round_matches) < expected_pairs + (1 if has_bye else 0):
            return

        await self.__match_manager.save_swiss_round(next_round_matches, valid_pairs, bye_team_id, has_bye)

    def __select_bye_team(self, swiss_group, standings: dict, current_round: int, matches_per_round: int) -> int:
        sorted_teams = sorted(standings.items(), key=lambda x: x[1])
        previous_byes = self.__get_previous_byes(swiss_group, current_round, matches_per_round)

        for team_id, score in sorted_teams:
            if team_id not in previous_byes:
                return team_id

        return sorted_teams[0][0]

    def __get_previous_byes(self, swiss_group, current_round: int, matches_per_round: int) -> set:
        previous_matches = swiss_group.matches[:current_round * matches_per_round]
        bye_teams = set()

        for i in range(0, len(previous_matches), matches_per_round):
            round_matches = previous_matches[i:i + matches_per_round]
            for match in round_matches:
                if match.team2_id is None and match.team1_id is not None:
                    bye_teams.add(match.team1_id)
                    break

        return bye_teams

    def __find_valid_pairing(self, team_ids, standings, swiss_group, current_round: int, matches_per_round: int,
                             used_teams: set):
        team_list = [t for t in team_ids if t not in used_teams]
        random.shuffle(team_list)
        expected_pairs = len(team_list) // 2

        max_diff = 1
        while max_diff <= 3:
            for _ in range(10):
                random.shuffle(team_list)
                temp_pairs = []
                temp_available = set(team_list)

                for team in team_list:
                    if team not in temp_available:
                        continue

                    possible_opponents = [
                        opp for opp in temp_available
                        if team != opp and abs(standings[team] - standings[opp]) <= max_diff
                           and not self.__teams_met_previously(swiss_group, team, opp, current_round, matches_per_round)
                    ]

                    if possible_opponents:
                        opponent = min(possible_opponents, key=lambda t: abs(standings[team] - standings[t]))
                        temp_pairs.append((team, opponent))
                        temp_available.remove(team)
                        temp_available.remove(opponent)

                if len(temp_pairs) == expected_pairs:
                    return temp_pairs

            max_diff += 1

        max_diff = 1
        while max_diff <= 3:
            for _ in range(10):
                random.shuffle(team_list)
                temp_pairs = []
                temp_available = set(team_list)

                for team in team_list:
                    if team not in temp_available:
                        continue

                    possible_opponents = [
                        opp for opp in temp_available
                        if team != opp and abs(standings[team] - standings[opp]) <= max_diff
                    ]

                    if possible_opponents:
                        opponent = min(possible_opponents, key=lambda t: abs(standings[team] - standings[t]))
                        temp_pairs.append((team, opponent))
                        temp_available.remove(team)
                        temp_available.remove(opponent)

                if len(temp_pairs) == expected_pairs:
                    return temp_pairs

            max_diff += 1

        return None

    def __calculate_standings(self, swiss_group, current_round: int, matches_per_round: int) -> dict[int, float]:
        standings = {team.id: 0.0 for team in swiss_group.teams}
        completed_matches = swiss_group.matches[:current_round * matches_per_round]

        for match in completed_matches:
            if match.team2_id is None and match.team1_score is not None:
                standings[match.team1_id] += 1.0
            elif match.team1_score is not None and match.team2_score is not None:
                if match.team1_score > match.team2_score:
                    standings[match.team1_id] += 1.0
                elif match.team2_score > match.team1_score:
                    standings[match.team2_id] += 1.0
                else:
                    standings[match.team1_id] += 0.5
                    standings[match.team2_id] += 0.5

        return standings

    def __teams_met_previously(self, swiss_group, team1_id: int, team2_id: int, current_round: int,
                               matches_per_round: int) -> bool:
        previous_matches = swiss_group.matches[:current_round * matches_per_round]
        for match in previous_matches:
            if (match.team1_id == team1_id and match.team2_id == team2_id) or \
                    (match.team1_id == team2_id and match.team2_id == team1_id):
                return True
        return False

    async def __set_group_match_result(
        self,
        data: SetGroupMatchResultSchema,
        nomination_event_db: NominationEvent,
        user_db: User,
    ):
        match_db = await self.__match_manager.get_group_match_or_raise_if_not_found(
            data.match_id
        )
        self.__match_manager.raise_exception_if_match_not_related_to_nomination_event(
            nomination_event_db, match_db
        )

        time_since_finish = self.__nomination_event_manager.get_adjusted_time_difference(nomination_event_db.group_stage_finished_datetime)
        self.__nomination_event_manager.raise_exception_if_group_stage_datetime_finished(
            nomination_event_db, time_since_finish
        )

        await self.__match_manager.set_group_match_result(user_db, match_db, data, nomination_event_db.type)

    async def __set_bracket_match_result(
        self,
        data: SetBracketMatchResultSchema,
        nomination_event_db: NominationEvent,
        user_db: User,
    ):
        match_db = await self.__match_manager.get_group_match_or_raise_if_not_found(
            data.match_id
        )

        winner_id = match_db.team1_id if data.team1_score >= data.team2_score else match_db.team2_id
        team_db = await self.__team_manager.get_by_id_or_raise_if_not_found(winner_id)

        self.__match_manager.raise_exception_if_match_not_related_to_nomination_event(
            nomination_event_db, match_db
        )
        self.__match_manager.raise_exception_if_winner_not_in_match(match_db, team_db)

        time_since_finish = self.__nomination_event_manager.get_adjusted_time_difference(nomination_event_db.stage_finished_datetime)
        self.__nomination_event_manager.raise_exception_if_play_off_stage_datetime_finished(
            nomination_event_db, time_since_finish
        )

        self.__tournament_manger.raise_exception_if_play_off_stage_not_started(
            nomination_event_db
        )
        self.__match_manager.raise_exception_if_prev_match_was_not_judged(
            nomination_event_db, match_db
        )
        await self.__match_manager.set_bracket_match_result(user_db, match_db, team_db, data.team1_score, data.team2_score)
