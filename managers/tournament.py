from datetime import timedelta

from fastapi import HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from starlette import status

from db.crud.criteria.criteria import start_criteria_stage_db, finish_criteria_stage_db
from db.crud.nomination_event.nomination_event import (
    close_registration_nomination_event_db,
    start_tournament,
)
from db.crud.race_round.race_round import start_time_stage_db, finish_time_stage_db
from db.crud.team.team import team_check_existence_in_tournament_db
from db.crud.tournament.tournaments import (
    get_groups_of_tournament_db,
    get_count_of_participants_of_tournament_db,
    is_all_matches_finished_db,
    finish_group_stage_db,
    start_play_off_tournament_db,
    finish_play_off_stage_db,
    start_group_stage_db,
    is_all_bracket_matches_finished_db,
    is_all_group_matches_finished_db,
    start_swiss_stage_db,
    finish_swiss_stage_db,
)
from db.models.nomination_event import NominationEvent
from db.schemas.nomination_event.group_nomination_event import GroupNominationEventSchema
from db.schemas.nomination_event.nomination_event_type import NominationEventType
from db.schemas.nomination_event.olympyc_nomination_event import OlympicNominationEventSchema
from db.schemas.team.team import TeamSchema


class TournamentManager:
    __db: AsyncSession

    def __init__(self, db):
        self.__db = db

        self.__invalid_group_count_error = "invalid group count"
        self.__invalid_rounds_count_error = "invalid rounds count"
        self.__not_all_matches_finished_error = "not all matches are finished"
        self.__group_stage_not_finished_error = "group stage is not finished"
        self.__group_stage_finished_error = "group stage is finished"
        self.__group_stage_already_finished_error = "group stage is already finished"
        self.__top_count_wrong_error = "top count parameter is wrong"
        self.__wrong_teams_provided = "wrong teams provided"
        self.__play_off_stage_already_started = "play off stage already started"
        self.__play_off_stage_not_finished_error = "play off stage not finished"
        self.__play_off_stage_already_finished_error = "play off stage already finished"
        self.__play_off_stage_not_started = "play off stage not started"
        self.__not_all_race_rounds_finished = "not all race_rounds_finished"
        self.__criteria_stage_finished = "criteria stage finished"
        self.__team_count_wrong_error = "amount of teams should be at least 3"
        self.__nomination_type_wrong_error = "nomination type is wrong"

    async def start_group_stage(
        self, nomination_event_db: type(NominationEvent), group_count: int
    ):
        self.validate_group_count(group_count, nomination_event_db)
        await close_registration_nomination_event_db(self.__db, nomination_event_db)
        await start_group_stage_db(self.__db, nomination_event_db, group_count)

    async def start_swiss_stage(
        self, nomination_event_db: type(NominationEvent), rounds_count: int
    ):
        self.validate_rounds_count(rounds_count, nomination_event_db)
        await close_registration_nomination_event_db(self.__db, nomination_event_db)
        await start_swiss_stage_db(self.__db, nomination_event_db, rounds_count)

    async def finish_swiss_stage(self, nomination_event_db):
        # self.raise_exception_if_not_all_rounds_finished(nomination_event_db)
        await finish_swiss_stage_db(self.__db, nomination_event_db)

    async def start_time_stage(self, nomination_event_db):
        await close_registration_nomination_event_db(self.__db, nomination_event_db)
        await start_time_stage_db(self.__db, nomination_event_db)

    async def finish_time_stage(self, nomination_event_db):
        self.raise_exception_if_not_all_rounds_finished(nomination_event_db)
        await finish_time_stage_db(self.__db, nomination_event_db)

    def get_groups_of_tournament(self, nomination_event_db: type(NominationEvent)):
        return get_groups_of_tournament_db(nomination_event_db)

    async def finish_group_stage(self, nomination_event_db):
        self.raise_exception_if_not_all_rounds_finished(nomination_event_db)
        await finish_group_stage_db(self.__db, nomination_event_db)

    async def start_play_off_tournament(
        self, nomination_event_db: type(NominationEvent), teams: list[TeamSchema]
    ):
        await start_play_off_tournament_db(self.__db, nomination_event_db, teams)

    async def finish_play_off_stage(self, nomination_event_db):
        await finish_play_off_stage_db(self.__db, nomination_event_db)

    async def start_criteria_stage(self, nomination_event_db):
        await close_registration_nomination_event_db(self.__db, nomination_event_db)
        await start_tournament(self.__db, nomination_event_db)
        await start_criteria_stage_db(self.__db, nomination_event_db)

    async def finish_criteria_stage(self, nomination_event_db):
        self.raise_exception_if_not_all_rounds_finished(nomination_event_db)
        await finish_criteria_stage_db(self.__db, nomination_event_db)

    def validate_group_count(
        self, group_count: int, nomination_event_db: type(NominationEvent)
    ):
        team_count = get_count_of_participants_of_tournament_db(nomination_event_db)
        max_group_amount = int(team_count / 2)
        self.raise_exception_if_team_count_wrong(team_count)
        if team_count <= 2 and group_count >= 2:
            self.raise_exception_if_group_count_wrong()
        if group_count > team_count:
            self.raise_exception_if_group_count_wrong()
        if group_count > max_group_amount:
            self.raise_exception_if_group_count_wrong()

    def validate_rounds_count(
        self, rounds_count: int, nomination_event_db: type(NominationEvent)
    ):
        team_count = get_count_of_participants_of_tournament_db(nomination_event_db)

        import math
        min_rounds = math.ceil(math.log2(team_count))
        max_rounds = team_count - 1

        if rounds_count < min_rounds or rounds_count > max_rounds:
            self.raise_exception_if_rounds_count_wrong()

    def raise_exception_if_rounds_count_wrong(self):
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail={"error": self.__invalid_rounds_count_error},
        )

    def raise_exception_if_group_count_wrong(self):
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail={"error": self.__invalid_group_count_error},
        )

    def raise_exception_if_not_all_matches_finished(
        self, nomination_event_db: type(NominationEvent)
    ):
        all_matches_finished = is_all_matches_finished_db(nomination_event_db)
        if not all_matches_finished:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail={"error": self.__not_all_matches_finished_error},
            )

    def raise_exception_if_group_stage_not_finished(
        self, nomination_event_db: type(NominationEvent)
    ):
        if not nomination_event_db.group_stage_finished:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail={"error": self.__group_stage_not_finished_error},
            )

    def raise_exception_if_group_stage_finished(
        self, nomination_event_db: type(NominationEvent)
    ):
        if nomination_event_db.group_stage_finished:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail={"error": self.__group_stage_finished_error},
            )

    def raise_exception_if_teams_not_in_tournament(
        self, teams: list[TeamSchema], nomination_event_db: type(NominationEvent)
    ):
        teams_in_tournament = team_check_existence_in_tournament_db(
            teams, nomination_event_db
        )
        if not teams_in_tournament:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail={"error": self.__wrong_teams_provided},
            )

    def raise_exception_if_play_off_stage_started(
        self, nomination_event_db: type(NominationEvent)
    ):
        if nomination_event_db.bracket is not None:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail={"error": self.__play_off_stage_already_started},
            )

    def raise_exception_if_play_off_stage_not_started(
        self, nomination_event_db: type(NominationEvent)
    ):
        if nomination_event_db.bracket is None:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail={"error": self.__play_off_stage_not_started},
            )

    def raise_exception_if_play_off_stage_finished(
        self, nomination_event_db: type(NominationEvent)
    ):
        if nomination_event_db.play_off_stage_finished:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail={"error": self.__play_off_stage_already_finished_error},
            )

    def raise_exception_if_team_count_wrong(self, team_count):
        if team_count < 2:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail={"error": self.__team_count_wrong_error},
            )

    def raise_exception_if_nomination_type_wrong_or_get_nomination_schema(self, nomination_event):
        if nomination_event.type == NominationEventType.group:
            specific_nomination_event = GroupNominationEventSchema(
                event_id=nomination_event.event_id,
                nomination_id=nomination_event.nomination_id
            )
            return specific_nomination_event
        elif nomination_event.type == NominationEventType.olympic:
            specific_nomination_event = OlympicNominationEventSchema(
                event_id=nomination_event.event_id,
                nomination_id=nomination_event.nomination_id
            )
            return specific_nomination_event

        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail={"error": self.__nomination_type_wrong_error},
        )

    def raise_exception_if_not_all_rounds_finished(
        self, nomination_event_db: type(NominationEvent)
    ):
        if not all(
            [
                race_round_db.result is not None
                for race_round_db in nomination_event_db.race_rounds
            ]
        ):
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail={"error": self.__not_all_race_rounds_finished},
            )

    def raise_exception_if_criteria_stage_finished(
        self, nomination_event_db: type(NominationEvent), time_since_finish: timedelta
    ):
        if nomination_event_db.criteria_stage_finished and time_since_finish > timedelta(minutes=30):
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail={"error": self.__criteria_stage_finished},
            )

    def raise_exception_if_not_all_group_matches_finished(self, nomination_event_db):
        group_matches_finished = is_all_group_matches_finished_db(nomination_event_db)
        if not group_matches_finished:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail={"error": self.__not_all_matches_finished_error},
            )

    def raise_exception_if_not_all_bracket_matches_finished(
        self, nomination_event_db: type(NominationEvent)
    ):
        bracket_matches_finished = is_all_bracket_matches_finished_db(
            nomination_event_db
        )
        if not bracket_matches_finished:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail={"error": self.__not_all_matches_finished_error},
            )
