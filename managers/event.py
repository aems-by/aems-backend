from fastapi import HTTPException, UploadFile
from sqlalchemy.orm import Session
from starlette import status

from db.crud.event.event import (
    create_event_db,
    get_events_with_nominations_db,
    get_event_by_name_db,
    update_event_db,
    get_event_by_id_db,
)
from db.models.event import Event
from db.schemas.event.event_by_id import EventWithNominationsSchema
from db.schemas.event.event_create import EventCreateSchema
from db.schemas.event.event_get import EventGetSchema
from db.schemas.event.event_update import EventUpdateSchema
from db.schemas.file_params.file_extensions import FileExtensions
from db.schemas.file_params.file_save_path import FileSavePath
from db.schemas.file_params.file_size_limits import FileSizeLimit
from db.schemas.file_params.file_types import FileType
from db.schemas.nomination.nomination_get import NominationGetSchema
from managers.file_manager import FileManager


class EventManager:

    __db: Session

    def __init__(self, db: Session):
        self.__db = db

        self.__event_name_taken_error = "event name taken"
        self.__event_does_not_exist_error = "event does not exist"
        self.__wrong_event_owner_error = "this event is not yours"
        self.__user_not_in_judge_command_error = "user not in judge command"

    def get_by_id(self, event_id: int) -> Event | None:
        return get_event_by_id_db(self.__db, event_id)

    def get_events_with_nominations(
        self, offset, limit
    ) -> list[EventWithNominationsSchema]:
        return get_events_with_nominations_db(self.__db, offset, limit)

    async def create(
        self,
        event: EventCreateSchema,
        logo: UploadFile,
        rules: UploadFile,
        owner_id: int,
    ):
        event_db = get_event_by_name_db(self.__db, event.name)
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
        logo_file_manager.validate_file_size(FileSizeLimit.IMG_limit)
        logo_path = await logo_file_manager.save_file(FileSavePath.IMG)

        rules_file_manager = FileManager()
        await rules_file_manager.get_file_info(rules)
        rules_file_manager.validate_file_extension(
            rules.filename, FileExtensions.DOC.value
        )
        rules_file_manager.validate_file_size(FileSizeLimit.DOC_limit)
        rule_path = await rules_file_manager.save_file(FileSavePath.DOC)

        create_event_db(self.__db, event, logo_path, rule_path, owner_id)

    def update(self, event_data: EventUpdateSchema):
        if event_data.name:
            event_db = get_event_by_name_db(self.__db, event_data.name)
            self.raise_exception_if_name_taken(event_db)
        event_db = self.get_by_id_or_raise_if_not_found(event_data.id)
        update_event_db(self.__db, event_db, event_data)

    def get_by_id_or_raise_if_not_found(self, event_id: int) -> type(Event):
        event_db = get_event_by_id_db(self.__db, event_id)
        self.raise_exception_if_event_not_found(event_db)
        return event_db

    def get_event_with_nominations_by_id_or_raise_exception_if_not_found(
        self, event_id: int
    ) -> EventWithNominationsSchema:
        event_db = self.get_by_id_or_raise_if_not_found(event_id)
        return EventWithNominationsSchema(
            event=EventGetSchema.from_orm(event_db),
            nominations=[
                NominationGetSchema.from_orm(nomination_db)
                for nomination_db in event_db.nominations
            ],
        )

    def raise_exception_if_event_not_found(self, event_db: Event | None):
        if not event_db:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail={"error": self.__event_does_not_exist_error},
            )

    def raise_exception_if_owner_wrong(self, event_db: type(Event), user_id: int):
        if event_db.owner_id != user_id:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail={"error": self.__wrong_event_owner_error},
            )

    def raise_exception_if_name_taken(self, event_db: Event | None):
        if event_db:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail={"error": self.__event_name_taken_error},
            )
