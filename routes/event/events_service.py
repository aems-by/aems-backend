from fastapi import UploadFile, BackgroundTasks, HTTPException, Request
from sqlalchemy.orm import Session
from starlette import status
from starlette.responses import Response

from db.schemas.event.event_by_id import EventWithNominationsSchema
from managers.event import EventManager
from managers.organizer import OrganizerManager
from managers.token import TokenManager
from managers.user import UserManager
from managers.webhook_manager import WebhookManager
from routes.event_registration.event_registration_service import (
    EventRegistrationService,
)
from utils.ip_access import has_foreign_access


class EventsService:

    def __init__(self, db: Session):
        self.__db = db
        self.__token_manager = TokenManager(db)
        self.__user_manager = UserManager(db)
        self.__event_manager = EventManager(db)
        self.__organizer_manager = OrganizerManager(db)

        self.__event_created_message = "event created"
        self.__event_updated_message = "event updated"
        self.__event_deleted_message = "event deleted"
        self.__logo_updated_message = "logo updated"
        self.__rules_updated_message = "rules updated"

    def get_by_id(self, event_id: int) -> EventWithNominationsSchema:
        data = self.__event_manager.get_event_with_nominations_by_id_or_raise_exception_if_not_found(
            event_id
        )
        return data

    def get_with_nominations(
        self,
        published: bool | None,
        event_name_chars: str | None,
        levels: list[str],
        offset: int,
        limit: int,
    ) -> list[EventWithNominationsSchema]:
        events_nominations = self.__event_manager.get_events_with_nominations(
            published, event_name_chars, levels, offset, limit
        )
        return events_nominations

    def get_all_events_judged_nominations(
        self, event_id: int, response: Response, token: str
    ):
        decoded_token = self.__token_manager.decode_token(token, response)
        event_db = self.__event_manager.get_by_id_or_raise_if_not_found(event_id)

        return self.__event_manager.get_all_events_judged_nominations(
            event_db,
            decoded_token.user_id,
            has_foreign_access(None, decoded_token.role),
        )

    def get_events_related_to_date(
        self,
        published: bool | None,
        event_name_chars: str | None,
        levels: list[str],
        date: str | None,
        offset: int,
        limit: int,
    ) -> dict[str, list[EventWithNominationsSchema]]:
        events_nominations = self.__event_manager.get_events_with_nominations(
            published, event_name_chars, levels, offset, limit
        )
        return self.__event_manager.group_event_with_nominations_by_date(
            events_nominations, date
        )

    def get_with_nominations_by_owner(
        self,
        response: Response,
        token: str,
        request: Request,
        is_owner: bool | None,
        published: bool | None,
        event_name_chars: str | None,
        levels: list[str],
        offset: int,
        limit: int,
    ):
        decoded_token = self.__token_manager.decode_token(token, response)

        # чужие мероприятия администратору отдаются только с адреса
        # полного доступа (201.58.181.127) — иначе видно лишь своё
        foreign_access = has_foreign_access(request, decoded_token.role)
        if is_owner is False and not foreign_access:
            return []
        if is_owner is True and foreign_access:
            is_owner = None

        events_nominations = self.__event_manager.get_events_with_nominations_by_owner(
            is_owner,
            decoded_token.user_id,
            published,
            event_name_chars,
            levels,
            offset,
            limit,
        )
        return events_nominations

    def get_with_nominations_by_judge_in_command(
        self,
        response: Response,
        token: str,
        published: bool | None,
        event_name_chars: str | None,
        levels: list[str],
        offset: int,
        limit: int,
    ):
        decoded_token = self.__token_manager.decode_token(token, response)
        events_nominations = (
            self.__event_manager.get_events_with_nominations_by_judge_in_command(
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
        rules: UploadFile | None,
    ) -> dict[str, str]:
        event = self.__event_manager.parse_create_schema(event_data)
        decoded_token = self.__token_manager.decode_token(token, response)
        self.__user_manager.raise_exception_if_user_specialist(decoded_token.role)

        if event.event_type not in {"competition", "registration"}:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail={"error": "invalid event type"},
            )
        if event.registration_mode not in {"auto", "manual"}:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail={"error": "invalid registration mode"},
            )
        if (
            event.capacity_limit is not None
            and event.capacity_limit < 1
        ):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail={"error": "capacity limit must be positive"},
            )

        # Мероприятие (только регистрация) создаётся без положения и без
        # компетенций; для соревнования PDF-положение обязательно.
        if event.event_type != "registration" and rules is None:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail={"error": "regulation file is required"},
            )

        event_id = await self.__event_manager.create(
            event, logo, rules, background_tasks, decoded_token.user_id
        )
        self.__organizer_manager.process_organizers(event.organizers, event_id)

        # вебхук: новое мероприятие создано
        WebhookManager(self.__db).dispatch(
            decoded_token.user_id,
            "event.created",
            {
                "id": event_id,
                "name": event.name,
                "event_type": event.event_type,
                "url": f"https://aems.by/events/{event_id}",
            },
            background_tasks,
        )

        # системные поля формы регистрации (Фамилия/Имя/Отчество/Почта)
        if event.event_type == "registration":
            EventRegistrationService(self.__db).seed_system_fields(event_id)

        return {"message": self.__event_created_message}

    def update(
        self,
        response: Response,
        token: str,
        event_data: str,
        request: Request,
    ) -> dict[str, str]:
        event = self.__event_manager.parse_update_schema(event_data)
        decoded_token = self.__token_manager.decode_token(token, response)

        event_db = self.__event_manager.get_by_id_or_raise_if_not_found(event.id)
        self.__event_manager.raise_exception_if_user_not_judge_or_owner(
            event_db,
            decoded_token.user_id,
            has_foreign_access(request, decoded_token.role),
        )

        self.__event_manager.update_event_organizers(event_db, event)
        self.__event_manager.update(event)
        return {"message": self.__event_updated_message}

    def update_logo(
        self,
        response: Response,
        token: str,
        event_id: str,
        logo: UploadFile,
        background_tasks: BackgroundTasks,
        request: Request,
    ):
        decoded_token = self.__token_manager.decode_token(token, response)
        event_id = self.__event_manager.parse_event_id(event_id)
        event_db = self.__event_manager.get_by_id_or_raise_if_not_found(event_id)
        self.__event_manager.raise_exception_if_owner_wrong(
            event_db,
            decoded_token.user_id,
            has_foreign_access(request, decoded_token.role),
        )
        self.__event_manager.update_logo(event_db, logo, background_tasks)
        return {"message": self.__logo_updated_message}

    async def update_rules(
        self,
        response: Response,
        token: str,
        event_id: str,
        rules: UploadFile,
        background_tasks: BackgroundTasks,
        request: Request,
    ):
        decoded_token = self.__token_manager.decode_token(token, response)
        event_id = self.__event_manager.parse_event_id(event_id)
        event_db = self.__event_manager.get_by_id_or_raise_if_not_found(event_id)
        self.__event_manager.raise_exception_if_owner_wrong(
            event_db,
            decoded_token.user_id,
            has_foreign_access(request, decoded_token.role),
        )
        await self.__event_manager.update_rules(event_db, rules, background_tasks)
        return {"message": self.__rules_updated_message}

    async def upload_event_photos(
        self,
        response: Response,
        token: str,
        event_id: int,
        photos: list[UploadFile],
        request: Request,
    ):
        decoded_token = self.__token_manager.decode_token(token, response)
        event_db = self.__event_manager.get_by_id_or_raise_if_not_found(event_id)
        self.__event_manager.raise_exception_if_user_not_judge_or_owner(
            event_db,
            decoded_token.user_id,
            has_foreign_access(request, decoded_token.role),
        )

        return await self.__event_manager.upload_event_photos(event_id, photos)

    def get_event_photos(self, event_id: int):
        return self.__event_manager.get_event_photos(event_id)

    def delete_event_photos(
        self,
        response: Response,
        token: str,
        event_id: int,
        photos: list[str],
        background_tasks: BackgroundTasks,
        request: Request,
    ):
        decoded_token = self.__token_manager.decode_token(token, response)
        event_db = self.__event_manager.get_by_id_or_raise_if_not_found(event_id)
        self.__event_manager.raise_exception_if_user_not_judge_or_owner(
            event_db,
            decoded_token.user_id,
            has_foreign_access(request, decoded_token.role),
        )

        return self.__event_manager.delete_event_photos(event_id, photos, background_tasks)

    def get_event_with_nominations_and_team_participants(
        self, response: Response, token: str, event_id: int
    ):
        decoded_token = self.__token_manager.decode_token(token, response)
        event_db = self.__event_manager.get_by_id_or_raise_if_not_found(event_id)
        return self.__event_manager.get_event_with_nominations_and_team_participants(
            decoded_token.user_id,
            event_db,
            has_foreign_access(None, decoded_token.role),
        )

    def get_event_with_team_participants(
        self, response: Response, token: str, event_id: int
    ):
        decoded_token = self.__token_manager.decode_token(token, response)
        event_db = self.__event_manager.get_by_id_or_raise_if_not_found(event_id)
        return self.__event_manager.get_event_with_team_participants(
            decoded_token.user_id,
            event_db,
            has_foreign_access(None, decoded_token.role),
        )

    def get_event_teams_not_related(
        self, response: Response, token: str, event_id: int, offset: int, limit: int
    ):
        decoded_token = self.__token_manager.decode_token(token, response)
        event_db = self.__event_manager.get_by_id_or_raise_if_not_found(event_id)
        # администратор с адреса полного доступа видит все команды системы
        teams_user_id: int | None = decoded_token.user_id
        if decoded_token.role == "admin" and has_foreign_access(
            None, decoded_token.role
        ):
            teams_user_id = None
        return self.__event_manager.get_event_teams_not_related(
            event_db, offset, limit, teams_user_id
        )

    def delete_event(
        self, response: Response, token: str, event_id: int, request: Request
    ):
        decoded_token = self.__token_manager.decode_token(token, response)
        event_db = self.__event_manager.get_by_id_or_raise_if_not_found(event_id)

        self.__event_manager.raise_exception_if_not_owner_or_admin(
            event_db,
            decoded_token.user_id,
            decoded_token.role,
            has_foreign_access(request, decoded_token.role),
        )

        self.__event_manager.delete_event(event_db)
        return {"message": self.__event_deleted_message}
