from fastapi import UploadFile, BackgroundTasks
from sqlalchemy.ext.asyncio import AsyncSession
from starlette.responses import Response

from db.schemas.event.event_by_id import EventWithNominationsSchema
from managers.event import EventManager
from managers.organizer import OrganizerManager
from managers.token import TokenManager
from managers.user import UserManager


class EventsService:

    def __init__(self, db: AsyncSession):
        self.__token_manager = TokenManager(db)
        self.__user_manager = UserManager(db)
        self.__event_manager = EventManager(db)
        self.__organizer_manager = OrganizerManager(db)

        self.__event_created_message = "event created"
        self.__event_updated_message = "event updated"
        self.__event_deleted_message = "event deleted"
        self.__logo_updated_message = "logo updated"
        self.__rules_updated_message = "rules updated"

    async def get_by_id(self, event_id: int) -> EventWithNominationsSchema:
        data = await self.__event_manager.get_event_with_nominations_by_id_or_raise_exception_if_not_found(
            event_id
        )
        return data

    async def get_with_nominations(
        self,
        published: bool | None,
        event_name_chars: str | None,
        levels: list[str],
        offset: int,
        limit: int,
    ) -> list[EventWithNominationsSchema]:
        events_nominations = await self.__event_manager.get_events_with_nominations(
            published, event_name_chars, levels, offset, limit
        )
        return events_nominations

    async def get_all_events_judged_nominations(
        self, event_id: int, response: Response, token: str
    ):
        decoded_token = await self.__token_manager.decode_token(token, response)
        event_db = await self.__event_manager.get_by_id_or_raise_if_not_found(event_id)

        return await self.__event_manager.get_all_events_judged_nominations(
            event_db, decoded_token.user_id
        )

    async def get_events_related_to_date(
        self,
        published: bool | None,
        event_name_chars: str | None,
        levels: list[str],
        date: str | None,
        offset: int,
        limit: int,
    ) -> dict[str, list[EventWithNominationsSchema]]:
        events_nominations = await self.__event_manager.get_events_with_nominations(
            published, event_name_chars, levels, offset, limit
        )
        return self.__event_manager.group_event_with_nominations_by_date(
            events_nominations, date
        )

    async def get_with_nominations_by_owner(
        self,
        response: Response,
        token: str,
        is_owner: bool | None,
        published: bool | None,
        event_name_chars: str | None,
        levels: list[str],
        offset: int,
        limit: int,
    ):
        decoded_token = await self.__token_manager.decode_token(token, response)
        events_nominations = await self.__event_manager.get_events_with_nominations_by_owner(
            is_owner,
            decoded_token.user_id,
            published,
            event_name_chars,
            levels,
            offset,
            limit,
        )
        return events_nominations

    async def get_with_nominations_by_judge_in_command(
        self,
        response: Response,
        token: str,
        published: bool | None,
        event_name_chars: str | None,
        levels: list[str],
        offset: int,
        limit: int,
    ):
        decoded_token = await self.__token_manager.decode_token(token, response)
        events_nominations = (
            await self.__event_manager.get_events_with_nominations_by_judge_in_command(
                decoded_token.user_id,
                published,
                event_name_chars,
                levels,
                offset,
                limit,
            )
        )
        return events_nominations

    async def create(
        self,
        response: Response,
        token: str,
        background_tasks: BackgroundTasks,
        event_data: str,
        logo: UploadFile,
        rules: UploadFile,
    ) -> dict[str, str]:
        event = self.__event_manager.parse_create_schema(event_data)
        decoded_token = await self.__token_manager.decode_token(token, response)
        self.__user_manager.raise_exception_if_user_specialist(decoded_token.role)
        event_id = await self.__event_manager.create(
            event, logo, rules, background_tasks, decoded_token.user_id
        )
        await self.__organizer_manager.process_organizers(event.organizers, event_id)

        return {"message": self.__event_created_message}

    async def update(
        self,
        response: Response,
        token: str,
        event_data: str,
    ) -> dict[str, str]:
        event = self.__event_manager.parse_update_schema(event_data)
        decoded_token = await self.__token_manager.decode_token(token, response)

        event_db = await self.__event_manager.get_by_id_or_raise_if_not_found(event.id)
        await self.__event_manager.raise_exception_if_user_not_judge_or_owner(event_db, decoded_token.user_id)
        
        await self.__event_manager.update_event_organizers(event_db, event)
        await self.__event_manager.update(event)
        return {"message": self.__event_updated_message}

    async def update_logo(
        self,
        response: Response,
        token: str,
        event_id: str,
        logo: UploadFile,
        background_tasks: BackgroundTasks,
    ):
        decoded_token = await self.__token_manager.decode_token(token, response)

        event_id = await self.__event_manager.parse_event_id(event_id)
        event_db = await self.__event_manager.get_by_id_or_raise_if_not_found(event_id)
        await self.__event_manager.raise_exception_if_owner_wrong(
            event_db, decoded_token.user_id
        )
        await self.__event_manager.update_logo(event_db, logo, background_tasks)
        return {"message": self.__logo_updated_message}

    async def update_rules(
        self,
        response: Response,
        token: str,
        event_id: str,
        rules: UploadFile,
        background_tasks: BackgroundTasks,
    ):
        decoded_token = await self.__token_manager.decode_token(token, response)

        event_id = await self.__event_manager.parse_event_id(event_id)
        event_db = await self.__event_manager.get_by_id_or_raise_if_not_found(event_id)
        await self.__event_manager.raise_exception_if_owner_wrong(
            event_db, decoded_token.user_id
        )
        await self.__event_manager.update_rules(event_db, rules, background_tasks)
        return {"message": self.__rules_updated_message}

    async def upload_event_photos(
        self, response: Response, token: str, event_id: int, photos: list[UploadFile]
    ):
        decoded_token = await self.__token_manager.decode_token(token, response)
        event_db = await self.__event_manager.get_by_id_or_raise_if_not_found(event_id)
        await self.__event_manager.raise_exception_if_user_not_judge_or_owner(event_db, decoded_token.user_id)

        return await self.__event_manager.upload_event_photos(event_id, photos)

    def get_event_photos(self, event_id: int):
        return self.__event_manager.get_event_photos(event_id)

    async def delete_event_photos(
        self, response: Response, token: str, event_id: int, photos: list[str], background_tasks: BackgroundTasks
    ):
        decoded_token = await self.__token_manager.decode_token(token, response)
        event_db = await self.__event_manager.get_by_id_or_raise_if_not_found(event_id)
        await self.__event_manager.raise_exception_if_user_not_judge_or_owner(event_db, decoded_token.user_id)

        return await self.__event_manager.delete_event_photos(event_id, photos, background_tasks)

    async def get_event_with_nominations_and_team_participants(
        self, response: Response, token: str, event_id: int
    ):
        decoded_token = await self.__token_manager.decode_token(token, response)
        event_db = await self.__event_manager.get_by_id_or_raise_if_not_found(event_id)
        return await self.__event_manager.get_event_with_nominations_and_team_participants(
            decoded_token.user_id, event_db
        )

    async def get_event_with_team_participants(
        self, response: Response, token: str, event_id: int
    ):
        decoded_token = await self.__token_manager.decode_token(token, response)
        event_db = await self.__event_manager.get_by_id_or_raise_if_not_found(event_id)
        return await self.__event_manager.get_event_with_team_participants(
            decoded_token.user_id, event_db
        )

    async def get_event_teams_not_related(
        self, response: Response, token: str, event_id: int, offset: int, limit: int
    ):
        decoded_token = await self.__token_manager.decode_token(token, response)
        event_db = await self.__event_manager.get_by_id_or_raise_if_not_found(event_id)
        return await self.__event_manager.get_event_teams_not_related(
            event_db, offset, limit, decoded_token.user_id
        )

    async def delete_event(self, response: Response, token: str, event_id: int):
        decoded_token = await self.__token_manager.decode_token(token, response)
        event_db = await self.__event_manager.get_by_id_or_raise_if_not_found(event_id)

        self.__event_manager.raise_exception_if_not_owner_or_admin(
            event_db, decoded_token.user_id, decoded_token.role
        )

        await self.__event_manager.delete_event(event_db)
        return {"message": self.__event_deleted_message}
