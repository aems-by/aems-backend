from email.utils import parseaddr

from sqlalchemy.ext.asyncio import AsyncSession

from db.crud.nomination_event.nomination_event import get_judge_command_ids_db

from db.models.nomination_event import NominationEvent
from fastapi import HTTPException
from sqlalchemy.orm import Session
from starlette import status

from db.crud.team.team import (
    get_teams_db,
    get_teams_by_owner_db,
    create_team_db,
    update_team_db,
    get_team_by_name_db,
    get_team_by_id_db, delete_event_team_not_related_db, are_participants_in_nomination_event,
)
from db.models.team import Team
from db.models.user import User
from db.schemas.team.team_create import TeamCreateSchema
from db.schemas.team.team_update import TeamUpdateSchema
from db.schemas.team_participant.team_participant import TeamParticipantsSchema
from managers.participant import ParticipantManager


class TeamManager:
    __db: AsyncSession

    def __init__(self, db: AsyncSession):
        self.__db = db
        self.__participant_manager = ParticipantManager(db)  # todo extract

        self.__team_name_taken_error = "team name taken"
        self.__team_not_found_error = "team not found"
        self.__wrong_team_owner_error = "this team is not yours"
        self.__cant_append_participant_to_default_team_error = (
            "you cant not append participant to default team"
        )
        self.__cant_create_team_marked_as_default_error = (
            "you cant not name team as default"
        )
        self.__team_contains_email_address_error = "team cannot contain email address"
        self.__default_team_error = "default team is unchangeable"
        self.__user_has_no_access = "user doesn't have acces for this operation"
        self.__team_cannot_be_deleted = "team cannot be deleted"

    async def list(self, offset: int, limit: int) -> list[TeamParticipantsSchema]:
        teams_db = await get_teams_db(self.__db, offset, limit)
        teams = [TeamParticipantsSchema.from_orm(team_db) for team_db in teams_db]
        return teams

    async def list_by_owner(self, offset: int, limit: int, owner_id: int):
        teams_db = await get_teams_by_owner_db(self.__db, offset, limit, owner_id)
        teams = [TeamParticipantsSchema.from_orm(team_db) for team_db in teams_db]
        return teams

    async def create(self, team: TeamCreateSchema, user_db: User):
        participants_db = [
            await self.__participant_manager.get_by_id_or_raise_if_not_found(participant_id)
            for participant_id in team.participants_ids
        ]

        self.raise_exception_if_name_invalid(team.name)
        await create_team_db(self.__db, team, participants_db, user_db.id)

    async def update(self, team_db: type(Team), team_data: TeamUpdateSchema):
        await update_team_db(self.__db, team_db, team_data)

    async def get_by_name_or_raise_if_not_found(self, name: str) -> type(Team):
        team_db = await get_team_by_name_db(self.__db, name)
        self.raise_exception_if_not_found(team_db)
        return team_db

    def get_emails_of_team(self, team_db: Team):
        emails = set()
        for participant_db in team_db.participants:
            emails.add(participant_db.email)
        return emails

    async def get_team_name_from_team_name_or_participant_email(
        self, team_name_or_participant_email
    ):
        team_db = await get_team_by_name_db(self.__db, team_name_or_participant_email)
        if team_db:
            return team_db.name
        participant_db = await self.__participant_manager.get_by_email_or_raise_if_not_found(
            team_name_or_participant_email
        )
        if participant_db:
            return f"default_team_{participant_db.email}"

    async def get_teams_ids_of_nomination_event(
        self, nomination_event_db: type(NominationEvent)
    ):
        return {
            team_participant_db.team_id
            for team_participant_db in nomination_event_db.team_participants
        }

    async def get_by_id_and_owner_id(self, team_id: int, owner_id: int = None):
        team_db = await get_team_by_id_db(self.__db, team_id)
        if owner_id and team_db.creator_id != owner_id:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail={"error": self.__team_not_found_error},
            )

        return [TeamParticipantsSchema.from_orm(team_db)]

    async def get_by_id_or_raise_if_not_found(self, team_id: int) -> type(Team):
        team_db = await get_team_by_id_db(self.__db, team_id)
        self.raise_exception_if_not_found(team_db)
        return team_db

    async def get_by_id(self, team_id: int) -> type(Team) | None:
        team_db = await get_team_by_id_db(self.__db, team_id)
        return team_db

    async def are_participants_in_nomination_event(
        self,
        team_db: type(Team)
    ):
        return await are_participants_in_nomination_event(self.__db, team_db)

    async def delete_event_team_not_related(
        self,
        team_db: type(Team)
    ):
        await delete_event_team_not_related_db(
            self.__db, team_db
        )

    def raise_exception_if_not_found(self, team_db: Team):
        if team_db is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail={"error": self.__team_not_found_error},
            )

    def raise_exception_if_owner_wrong(self, team_db: type(Team), user_id: int):
        if team_db.creator_id != user_id:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail={"error": self.__wrong_team_owner_error},
            )

    def raise_exception_if_user_not_owner_or_judge(self, team_db: type(Team), nomination_event: type(NominationEvent), user_id: int):
        judge_command_ids = get_judge_command_ids_db(nomination_event)

        if team_db.creator_id != user_id and user_id not in judge_command_ids:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail={"error": self.__wrong_team_owner_error},
            )

    def raise_exception_if_name_taken(self, team_db: type(Team)):
        if team_db:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail={"error": self.__team_name_taken_error},
            )

    def raise_exception_if_name_invalid(self, team_name: str):
        if "@" in parseaddr(team_name)[1]:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail={"error": self.__team_contains_email_address_error},
            )
        if "default_team" in team_name:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail={"error": self.__cant_create_team_marked_as_default_error},
            )

    def raise_exception_if_team_default(self, team_name: str):
        if "default_team" in team_name:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail={"error": self.__default_team_error},
            )

    def raise_exception_if_not_owner_or_admin(self, team_db: Team, user_id: int, role: str):
        if user_id != team_db.creator_id and role != "admin":
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail={"error": self.__user_has_no_access}
            )

    async def raise_exception_if_team_participants_in_nomination_event(
        self,
        team_db: type(Team),
    ):
        if await self.are_participants_in_nomination_event(team_db):
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail={"error": self.__team_cannot_be_deleted},
            )
