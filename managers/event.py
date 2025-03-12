import datetime
import json
import os
from db.schemas.event.event_get import EventGetSchema
from db.schemas.nomination.nomination_get import NominationGetSchema
from sqlalchemy.ext.asyncio import AsyncSession
from fastapi import HTTPException, UploadFile, BackgroundTasks
from pydantic_core import ValidationError
from starlette import status

from db.crud.event.event import (
    check_if_user_judge_in_event_db,
    create_event_db,
    delete_event_db,
    get_events_judged_nominations_db,
    get_events_with_nominations_db,
    get_event_by_name_db,
    update_event_db,
    get_event_by_id_db,
    update_logo_db,
    update_rules_db,
    get_event_by_id_with_nominations_db,
    get_events_with_nominations_by_owner_db,
    get_events_with_nominations_by_judge_in_command_db,
    get_event_with_nominations_and_team_participants_db,
    get_event_with_team_participants_db,
    get_event_teams_not_related_db,
    update_event_organizers,
)
from db.models.event import Event
from db.schemas.event.event_by_id import EventWithNominationsSchema
from db.schemas.event.event_create import EventCreateSchema
from db.schemas.event.event_update import EventUpdateSchema
from db.schemas.file_params.file_extensions import FileExtensions
from db.schemas.file_params.file_save_path import FileSavePath
from db.schemas.file_params.file_size_limits import FileSizeLimitBytes
from db.schemas.organizer.organizer_get import OrganizerGetSchema
from managers.file_manager import FileManager
from utils.photo_manager import PhotoManager


class EventManager:

    __db: AsyncSession

    def __init__(self, db: AsyncSession):
        self.__db = db

        self.__event_name_taken_error = "event name taken"
        self.__event_does_not_exist_error = "event does not exist"
        self.__wrong_event_owner_error = "this event is not yours"
        self.__user_not_in_judge_command_error = "user not in judge command"
        self.__invalid_json = "invalid json"
        self.__invalid_event_id = "invalid event id"
        self.__user_has_no_access = "user doesn't have acces for this operation"
        self.__user_not_owner_or_judge = "user is not a part of event organizers"
        self.__event_photo_folder = "static/images/events/"
        self.__photos_uploaded = "photos uploaded successfully"
        self.__deleted_photos_from_event = "succesfully deleted photos from event"

    async def get_by_id(self, event_id: int) -> Event | None:
        return await get_event_by_id_db(self.__db, event_id)

    async def get_events_with_nominations(
        self,
        published: bool | None,
        event_name_chars: str | None,
        levels: list[str],
        offset: int,
        limit: int,
    ) -> list[EventWithNominationsSchema]:
        return await get_events_with_nominations_db(
            self.__db, published, event_name_chars, levels, offset, limit
        )

    async def get_all_events_judged_nominations(
        self, event_db: Event, user_id: int
    ) -> EventWithNominationsSchema:
        nominations_db = await get_events_judged_nominations_db(self.__db, event_db, user_id)

        event_schema = EventGetSchema.from_orm(event_db)
        nominations_schema = [
            NominationGetSchema(
                id=nomination.id,
                name=nomination.name,
                reglament=nomination_event.reglament,
                participant_count=len(nomination_event.team_participants),
                kind=nomination_event.type,
            )
            for nomination_event, nomination in nominations_db
        ]

        organizers = [OrganizerGetSchema.from_orm(organizer_db) for organizer_db in event_db.organizers]

        return EventWithNominationsSchema(
            event=event_schema, nominations=nominations_schema, organizers=organizers
        )

    async def get_events_with_nominations_by_owner(
        self,
        is_owner: bool | None,
        user_id: int,
        published: bool | None,
        event_name_chars: str | None,
        levels: list[str],
        offset: int,
        limit: int,
    ):
        return await get_events_with_nominations_by_owner_db(
            self.__db,
            is_owner,
            user_id,
            published,
            event_name_chars,
            levels,
            offset,
            limit,
        )

    async def get_events_with_nominations_by_judge_in_command(
        self,
        user_id: int,
        published: bool | None,
        event_name_chars: str | None,
        levels: list[str],
        offset: int,
        limit: int,
    ):
        return await get_events_with_nominations_by_judge_in_command_db(
            self.__db, user_id, published, event_name_chars, levels, offset, limit
        )

    async def create(
        self,
        event: EventCreateSchema,
        logo: UploadFile,
        rules: UploadFile,
        background_tasks,
        owner_id: int,
    ):
        event_db = await get_event_by_name_db(self.__db, event.name)
        if event_db:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail={"error": self.__event_name_taken_error},
            )

        logo_file_manager = FileManager()
        await logo_file_manager.get_file_info(logo)
        logo_file_manager.validate_file_extension(
            logo.filename, FileExtensions.IMG.value
        )
        logo_file_manager.validate_file_size(FileSizeLimitBytes.IMG_limit.value)
        logo_path = logo_file_manager.save_file(
            FileSavePath.IMG.value, background_tasks
        )

        rules_file_manager = FileManager()
        await rules_file_manager.get_file_info(rules)
        rules_file_manager.validate_file_extension(
            rules.filename, FileExtensions.DOC.value
        )
        rules_file_manager.validate_file_size(FileSizeLimitBytes.DOC_limit.value)
        rule_path = rules_file_manager.save_file(
            FileSavePath.DOC.value, background_tasks
        )

        return await create_event_db(self.__db, event, logo_path, rule_path, owner_id)

    async def update(self, event_data: EventUpdateSchema):
        if event_data.name:
            event_db = await get_event_by_name_db(self.__db, event_data.name)
            self.raise_exception_if_name_taken(event_db)
        event_db = await self.get_by_id_or_raise_if_not_found(event_data.id)
        await update_event_db(self.__db, event_db, event_data)

    async def update_event_organizers(self, event_db: Event, event_data: EventUpdateSchema):
        await update_event_organizers(self.__db, event_db, event_data)

    async def get_by_id_or_raise_if_not_found(self, event_id: int) -> type(Event):
        event_db = await get_event_by_id_db(self.__db, event_id)
        self.raise_exception_if_event_not_found(event_db)
        return event_db

    async def get_event_with_nominations_by_id_or_raise_exception_if_not_found(
        self, event_id: int
    ) -> EventWithNominationsSchema:
        event_db = await self.get_by_id_or_raise_if_not_found(event_id)
        return await get_event_by_id_with_nominations_db(self.__db, event_db)

    async def update_logo(
        self, event_db: type(Event), logo: UploadFile, background_tasks: BackgroundTasks
    ):
        logo_file_manager = FileManager()
        await logo_file_manager.delete_file(event_db.logo_path, background_tasks)

        await logo_file_manager.get_file_info(logo)

        logo_file_manager.validate_file_extension(
            logo.filename, FileExtensions.IMG.value
        )
        logo_file_manager.validate_file_size(FileSizeLimitBytes.IMG_limit.value)
        logo_path = await logo_file_manager.save_file(
            FileSavePath.IMG.value, background_tasks
        )

        await update_logo_db(self.__db, event_db, logo_path)

    async def update_rules(
        self,
        event_db: type(Event),
        rules: UploadFile,
        background_tasks: BackgroundTasks,
    ):
        rules_file_manager = FileManager()
        await rules_file_manager.delete_file(event_db.event_rules, background_tasks)

        await rules_file_manager.get_file_info(rules)

        rules_file_manager.validate_file_extension(
            rules.filename, FileExtensions.DOC.value
        )
        rules_file_manager.validate_file_size(FileSizeLimitBytes.DOC_limit.value)
        logo_path = await rules_file_manager.save_file(
            FileSavePath.DOC.value, background_tasks
        )

        await update_rules_db(self.__db, event_db, logo_path)

    async def upload_event_photos(
        self, event_id: int, photos: list[UploadFile]
    ):
        folder_path = os.path.join(self.__event_photo_folder, str(event_id))
        os.makedirs(folder_path, exist_ok=True)

        photo_manager = PhotoManager()
        await photo_manager.process_and_save_images(photos, folder_path)
        return {"message": self.__photos_uploaded}

    def get_event_photos(
        self, event_id: int
    ):
        folder_path = os.path.join(self.__event_photo_folder, str(event_id))
        photos = []
        
        if os.path.isdir(folder_path):
            photos = [f for f in os.listdir(folder_path) if os.path.isfile(os.path.join(folder_path, f))]

        return photos

    async def delete_event_photos(
        self, event_id: int, photos_names: list[UploadFile], background_tasks: BackgroundTasks
    ):
        folder_path = os.path.join(self.__event_photo_folder, str(event_id))
        file_manager = FileManager()

        for photo in photos_names:
            await file_manager.delete_file(
                os.path.join(folder_path, photo), background_tasks
            )
        
        return {"message": self.__deleted_photos_from_event}

    def parse_create_schema(self, event_data: str):
        try:
            event: EventCreateSchema = EventCreateSchema(**json.loads(event_data))
        except (json.JSONDecodeError, ValidationError):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST, detail=self.__invalid_json
            )
        return event

    def parse_update_schema(self, event_data: str):
        try:
            event: EventUpdateSchema = EventUpdateSchema(**json.loads(event_data))
        except (json.JSONDecodeError, ValidationError):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST, detail=self.__invalid_json
            )
        return event

    async def parse_event_id(self, event_id: str):
        try:
            event_id = int(event_id)
        except ValueError:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST, detail=self.__invalid_event_id
            )
        return event_id

    def raise_exception_if_event_not_found(self, event_db: Event | None):
        if not event_db:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail={"error": self.__event_does_not_exist_error},
            )

    async def raise_exception_if_owner_wrong(self, event_db: type(Event), user_id: int):
        if event_db.owner_id != user_id:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail={"error": self.__wrong_event_owner_error},
            )

    async def raise_exception_if_user_not_judge_or_owner(self, event_db: Event, user_id: int):
        is_judge = await check_if_user_judge_in_event_db(self.__db, event_db.id, user_id)
        if not is_judge and event_db.owner_id != user_id:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail={"error": self.__user_not_owner_or_judge},
            )

    def raise_exception_if_name_taken(self, event_db: Event | None):
        if event_db:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail={"error": self.__event_name_taken_error},
            )

    def raise_exception_if_not_owner_or_admin(
        self, event_db: Event, user_id: int, role: str
    ):
        if user_id != event_db.owner_id and role != "admin":
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail={"error": self.__user_has_no_access},
            )

    async def get_event_with_nominations_and_team_participants(
        self, user_id: int, event_db: type(Event)
    ):
        return await get_event_with_nominations_and_team_participants_db(
            self.__db, user_id, event_db
        )

    async def get_event_with_team_participants(self, user_id: int, event_db: type(Event)):
        return await get_event_with_team_participants_db(self.__db, user_id, event_db)

    async def get_event_teams_not_related(
        self, event_db: type(Event), offset: int, limit: int, user_id: int
    ):
        return await get_event_teams_not_related_db(
            self.__db, event_db, offset, limit, user_id
        )

    def group_event_with_nominations_by_date(
        self, events_nominations: list[EventWithNominationsSchema], date: str
    ):
        if date is None:
            date = datetime.datetime.now().isoformat() + "Z"

        categorized_events = {"past": [], "future": [], "on_date": []}

        for event_nomination in events_nominations:
            if event_nomination.event.holding_finish_date < date:
                categorized_events["past"].append(event_nomination)
            elif event_nomination.event.holding_start_date > date:
                categorized_events["future"].append(event_nomination)

            if (
                date
                and event_nomination.event.holding_start_date
                <= date
                <= event_nomination.event.holding_finish_date
            ):
                categorized_events["on_date"].append(event_nomination)

        categorized_events["past"] = sorted(
            categorized_events["past"],
            key=lambda x: (x.event.holding_finish_date, x.event.name),
            reverse=True,
        )
        categorized_events["future"] = sorted(
            categorized_events["future"],
            key=lambda x: (x.event.holding_start_date, x.event.name),
        )
        categorized_events["on_date"] = sorted(
            categorized_events["on_date"],
            key=lambda x: (x.event.holding_start_date, x.event.name),
        )

        return categorized_events

    async def delete_event(self, event_db: Event):
        await delete_event_db(self.__db, event_db)
