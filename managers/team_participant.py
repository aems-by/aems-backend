from fastapi import HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from starlette import status

from db.crud.team_participant.team_participant import (
    append_participant_to_team_db,
    append_participants_to_team_db,
    delete_team_participants_list_db,
    delete_team_participants_list_from_all_event_nominations_db,
    get_team_participant_db,
    get_participants_by_relation_to_nomination_event_team_db,
    delete_participant_from_team_db, 
    delete_team_participant_from_all_event_nominations_db,
)
from db.models.nomination_event import NominationEvent
from db.models.participant import Participant
from db.models.team import Team


class TeamParticipantManager:
    __db: AsyncSession

    def __init__(self, db: AsyncSession):
        self.__db = db

        self.__participant_already_in_team_error = "participant already in team"
        self.__participant_not_in_team_error = "participant not in team"

    async def get_team_participant_of_raise_if_not_found(
        self, team_db: type(Team), participant_db: type(Participant)
    ):
        team_participant_db = await get_team_participant_db(
            self.__db, team_db, participant_db
        )
        if not team_participant_db:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail={"error": self.__participant_not_in_team_error},
            )
        return team_participant_db

    async def append_participant_to_team(
        self, participant_db: type(Participant), team_db: type(Team)
    ):
        await append_participant_to_team_db(self.__db, participant_db, team_db)

    async def append_participants_to_team(
        self, participants_dbs: set[type(Participant)], team_db: type(Team)
    ):
        await append_participants_to_team_db(self.__db, participants_dbs, team_db)

    async def get_participants_by_relation_to_nomination_event_team(
        self,
        nomination_event_db: type(NominationEvent),
        team_db: type(Team),
        related: bool,
    ):
        return await get_participants_by_relation_to_nomination_event_team_db(
            self.__db, nomination_event_db, team_db, related
        )

    async def delete_team_participant(
        self, participant_db: type(Participant), team_db: type(Team)
    ):
        self.raise_exception_if_participant_not_in_team(participant_db, team_db)
        team_participant_db = await self.get_team_participant_of_raise_if_not_found(
            team_db, participant_db
        )

        await delete_team_participant_from_all_event_nominations_db(
            self.__db, team_participant_db
        )
        await delete_participant_from_team_db(self.__db, participant_db, team_db)

    async def delete_team_participants(
        self, participants_db: list[type(Participant)], team_db: type(Team)
    ):
        team_participants_ids = []
        for participant in participants_db:
            self.raise_exception_if_participant_not_in_team(participant, team_db)
            team_participant = await self.get_team_participant_of_raise_if_not_found(team_db, participant)
            team_participants_ids.append(
                team_participant.id
            )
        
        await delete_team_participants_list_from_all_event_nominations_db(
            self.__db, team_participants_ids
        )
        await delete_team_participants_list_db(
            self.__db, team_participants_ids
        )

    def raise_exception_if_participant_already_in_team(
        self, participant_db: type(Participant), team_db: type(Team)
    ):
        if team_db in set(participant_db.teams):
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail={"error": self.__participant_already_in_team_error},
            )

    def raise_exception_if_participant_not_in_team(
        self, participant_db: type(Participant), team_db: type(Team)
    ):
        if not (team_db in set(participant_db.teams)):
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail={"error": self.__participant_not_in_team_error},
            )
