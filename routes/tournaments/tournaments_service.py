from starlette.responses import Response

from db.schemas.nomination_event.criteria_nomination_event import (
    CriteriaNominationEventSchema,
)
from db.schemas.nomination_event.nomination_event import NominationEventSchema
from db.schemas.nomination_event.olympyc_nomination_event import (
    OlympicNominationEventSchema,
)
from db.schemas.nomination_event.swiss_nomination_event import SwissNominationEventSchema
from db.schemas.nomination_event.time_nomination_event import TimeNominationEventSchema
from db.schemas.team.team import TeamSchema
from managers.criteria_manager import CriteriaManager
from managers.event import EventManager
from managers.nomination import NominationManager
from managers.nomination_event import NominationEventManager
from managers.team import TeamManager
from managers.token import TokenManager
from managers.tournament import TournamentManager
from managers.user import UserManager
from utils.retriever_util import Retriever


class TournamentService:

    def __init__(self, db):
        self.__event_manager = EventManager(db)
        self.__nomination_manager = NominationManager(db)
        self.__nomination_event_manager = NominationEventManager(db)
        self.__token_manager = TokenManager(db)
        self.__tournament_manager = TournamentManager(db)
        self.__team_manager = TeamManager(db)
        self.__user_manager = UserManager(db)
        self.__criteria_manager = CriteriaManager(db)

        self.__retriever = Retriever(db)

        self.__groups_created_message = "groups are created"
        self.__group_stage_finished_message = "group stage finished"
        self.__group_stage_not_finished_message = "group stage is not finished"
        self.__play_off_tournament_started = "play off stage started"
        self.__play_off_stage_finished_message = "play off stage finished"
        self.__play_off_stage_not_finished_message = "play off stage is not finished"
        self.__time_tournament_started = "time stage started"
        self.__time_tournament_finished = "time stage finished"
        self.__time_tournament_not_finished = "time stage is not finished"
        self.__criteria_tournament_started = "criteria tournament started"
        self.__criteria_tournament_finished = "criteria tournament finished"
        self.__criteria_tournament_not_finished = "criteria tournament is not finished"
        self.__tournament_not_finished = "tournament is not finished"
        self.__swiss_tournament_started = "swiss stage started"
        self.__swiss_stage_finished_message = "swiss stage finished"
        self.__swiss_stage_not_finished_message = "swiss stage is not finished"

    async def start_group_stage(
        self,
        response: Response,
        token: str,
        group_count: int,
        nomination_event: NominationEventSchema,
    ):
        specific_nomination_event = self.__tournament_manager.raise_exception_if_nomination_type_wrong_or_get_nomination_schema(nomination_event)

        decoded_token, user_db, event_db, nomination_db, nomination_event_db = (
            await self.__retriever.get_decoded_token_user_nomination_event_nomination_event_check_judge_in_command(
                response, token, specific_nomination_event
            )
        )
        teams = await self.__team_manager.get_teams_ids_of_nomination_event(
            nomination_event_db
        )
        self.__tournament_manager.raise_exception_if_team_count_wrong(len(teams))
        self.__nomination_event_manager.raise_exception_if_tournament_started(
            nomination_event_db
        )
        await self.__tournament_manager.start_group_stage(nomination_event_db, group_count)
        return {"message": self.__groups_created_message}

    async def get_finish_time(
        self,
        event_id: int,
        nomination_id: int
    ):
        event_db = await self.__event_manager.get_by_id_or_raise_if_not_found(event_id)
        nomination_db = (
            await self.__nomination_manager.get_by_id_or_raise_exception_if_not_found(
                nomination_id
            )
        )
        nomination_event_db = await self.__nomination_event_manager.get_by_event_nomination(
            event_db, nomination_db
        )
        self.__nomination_event_manager.raise_exception_if_not_found(
            nomination_event_db
        )

        if nomination_event_db.type == "olympic":
            return {
                "group_stage": nomination_event_db.group_stage_finished_datetime
                               or self.__group_stage_not_finished_message,
                "play_off_stage": nomination_event_db.stage_finished_datetime
                                  or self.__play_off_stage_not_finished_message
            }

        return {
            "stage": nomination_event_db.stage_finished_datetime
                     or self.__tournament_not_finished
        }

    async def get_groups_of_tournament(
        self,
        response: Response,
        token: str,
        nomination_event: OlympicNominationEventSchema,
    ):
        decoded_token, user_db, event_db, nomination_db, nomination_event_db = (
            await self.__retriever.get_decoded_token_user_nomination_event_nomination_event_check_judge_in_command(
                response, token, nomination_event
            )
        )
        return self.__tournament_manager.get_groups_of_tournament(nomination_event_db)

    async def finish_group_stage(
        self,
        response: Response,
        token: str,
        nomination_event: NominationEventSchema,
    ):
        specific_nomination_event = self.__tournament_manager.raise_exception_if_nomination_type_wrong_or_get_nomination_schema(nomination_event)
        decoded_token, user_db, event_db, nomination_db, nomination_event_db = (
            await self.__retriever.get_decoded_token_user_nomination_event_nomination_event_check_judge_in_command(
                response, token, specific_nomination_event
            )
        )
        self.__tournament_manager.raise_exception_if_not_all_matches_finished(
            nomination_event_db
        )
        self.__tournament_manager.raise_exception_if_group_stage_finished(
            nomination_event_db
        )
        self.__nomination_event_manager.raise_exception_if_tournament_not_started(
            nomination_event_db
        )
        await self.__tournament_manager.finish_group_stage(nomination_event_db)
        return {"message": self.__group_stage_finished_message}

    async def start_play_off_tournament(
        self,
        response: Response,
        token: str,
        nomination_event: OlympicNominationEventSchema,
        teams: list[TeamSchema],
    ):
        decoded_token, user_db, event_db, nomination_db, nomination_event_db = (
            await self.__retriever.get_decoded_token_user_nomination_event_nomination_event_check_judge_in_command(
                response, token, nomination_event
            )
        )

        self.__tournament_manager.raise_exception_if_teams_not_in_tournament(
            teams, nomination_event_db
        )
        self.__tournament_manager.raise_exception_if_not_all_group_matches_finished(
            nomination_event_db
        )
        self.__tournament_manager.raise_exception_if_team_count_wrong(len(teams))
        self.__tournament_manager.raise_exception_if_play_off_stage_started(
            nomination_event_db
        )
        await self.__tournament_manager.start_play_off_tournament(nomination_event_db, teams)
        return {"message": self.__play_off_tournament_started}

    async def finish_play_off_stage(
        self,
        response: Response,
        token: str,
        nomination_event: OlympicNominationEventSchema,
    ):
        decoded_token, user_db, event_db, nomination_db, nomination_event_db = (
            await self.__retriever.get_decoded_token_user_nomination_event_nomination_event_check_judge_in_command(
                response, token, nomination_event
            )
        )
        self.__tournament_manager.raise_exception_if_not_all_bracket_matches_finished(
            nomination_event_db
        )
        self.__nomination_event_manager.raise_exception_if_tournament_not_started(
            nomination_event_db
        )
        self.__tournament_manager.raise_exception_if_play_off_stage_finished(
            nomination_event_db
        )
        await self.__tournament_manager.finish_play_off_stage(nomination_event_db)
        return {"message": self.__play_off_stage_finished_message}

    async def start_time_tournament(
        self,
        response: Response,
        token: str,
        nomination_event: TimeNominationEventSchema,
    ):
        decoded_token, user_db, event_db, nomination_db, nomination_event_db = (
            await self.__retriever.get_decoded_token_user_nomination_event_nomination_event_check_judge_in_command(
                response, token, nomination_event
            )
        )
        self.__nomination_event_manager.raise_exception_if_tournament_started(
            nomination_event_db
        )
        await self.__nomination_event_manager.raise_exception_if_no_participants(
            nomination_event_db
        )
        await self.__tournament_manager.start_time_stage(nomination_event_db)
        return {"message": self.__time_tournament_started}

    async def finish_time_tournament(
        self,
        response: Response,
        token: str,
        nomination_event: TimeNominationEventSchema,
    ):
        decoded_token, user_db, event_db, nomination_db, nomination_event_db = (
            await self.__retriever.get_decoded_token_user_nomination_event_nomination_event_check_judge_in_command(
                response, token, nomination_event
            )
        )
        await self.__tournament_manager.finish_time_stage(nomination_event_db)
        return {"message": self.__time_tournament_finished}

    async def start_criteria_tournament(
        self,
        response: Response,
        token: str,
        nomination_event: CriteriaNominationEventSchema,
    ):
        decoded_token, user_db, event_db, nomination_db, nomination_event_db = (
            await self.__retriever.get_decoded_token_user_nomination_event_nomination_event_check_judge_in_command(
                response, token, nomination_event
            )
        )
        self.__nomination_event_manager.raise_exception_if_tournament_started(
            nomination_event_db
        )
        await self.__nomination_event_manager.raise_exception_if_no_participants(
            nomination_event_db
        )
        await self.__tournament_manager.start_criteria_stage(nomination_event_db)
        return {"message": self.__criteria_tournament_started}

    async def finish_criteria_tournament(
        self,
        response: Response,
        token: str,
        nomination_event: CriteriaNominationEventSchema,
    ):
        decoded_token, user_db, event_db, nomination_db, nomination_event_db = (
            await self.__retriever.get_decoded_token_user_nomination_event_nomination_event_check_judge_in_command(
                response, token, nomination_event
            )
        )
        self.__nomination_event_manager.raise_exception_if_tournament_not_started(
            nomination_event_db
        )
        await self.__criteria_manager.raise_exception_if_not_all_criterias_set(
            nomination_event_db
        )
        await self.__tournament_manager.finish_criteria_stage(nomination_event_db)
        return {"message": self.__criteria_tournament_finished}

    async def start_swiss_stage(
        self,
        response: Response,
        token: str,
        nomination_event: SwissNominationEventSchema,
        rounds_count: int
    ):
        decoded_token, user_db, event_db, nomination_db, nomination_event_db = (
            await self.__retriever.get_decoded_token_user_nomination_event_nomination_event_check_judge_in_command(
                response, token, nomination_event
            )
        )
        teams = await self.__team_manager.get_teams_ids_of_nomination_event(
            nomination_event_db
        )
        self.__tournament_manager.raise_exception_if_team_count_wrong(len(teams))
        self.__nomination_event_manager.raise_exception_if_tournament_started(
            nomination_event_db
        )
        await self.__tournament_manager.start_swiss_stage(nomination_event_db, rounds_count)
        return {"message": self.__swiss_tournament_started}

    async def finish_swiss_stage(
        self,
        response: Response,
        token: str,
        nomination_event: SwissNominationEventSchema,
    ):
        decoded_token, user_db, event_db, nomination_db, nomination_event_db = (
            await self.__retriever.get_decoded_token_user_nomination_event_nomination_event_check_judge_in_command(
                response, token, nomination_event
            )
        )
        self.__tournament_manager.raise_exception_if_not_all_group_matches_finished(
            nomination_event_db
        )
        self.__nomination_event_manager.raise_exception_if_tournament_not_started(
            nomination_event_db
        )
        self.__tournament_manager.raise_exception_if_group_stage_finished(
            nomination_event_db
        )
        await self.__tournament_manager.finish_swiss_stage(nomination_event_db)
        return {"message": self.__swiss_stage_finished_message}
