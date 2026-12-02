import json
from io import BytesIO

import pandas as pd

from db.schemas.participant.participant_search_result import ParticipantSearchResultSchema
from fastapi import HTTPException, UploadFile, BackgroundTasks
from pydantic import EmailStr
from sqlalchemy.orm import Session
from starlette import status

from db.crud.participant.participant import (
    get_participants_by_owner_db,
    get_participants_db,
    create_participant_db,
    get_participant_by_email_db,
    hide_participant_db,
    update_participant_db,
    get_participant_by_id_db,
    get_participant_stats_db, 
    get_participant_by_name_db, 
    get_participant_by_name_and_team_id_db,
    set_is_verified_db,
    get_is_verified,
    get_not_verified
)
from db.models.participant import Participant
from db.models.user import User
from db.schemas.file_params.file_extensions import FileExtensions
from db.schemas.file_params.file_save_path import FileSavePath
from db.schemas.file_params.file_size_limits import FileSizeLimitBytes
from db.schemas.participant.participant_create import ParticipantCreateSchema
from db.schemas.participant.participant_get import ParticipantGetSchema
from db.schemas.participant.participant_update import ParticipantUpdateSchema
from db.schemas.participant.participant_full_name import GetParticipantFullName
from db.schemas.user.user_role import UserRole
from managers.file_manager import FileManager
from utils.mappers import base_mapper


class ParticipantManager:
    __db: Session

    def __init__(self, db: Session):
        self.__db = db

        self.__email_taken_error = "email taken"
        self.__participant_not_found_error = "participant does not exist"
        self.__wrong_participant_owner_error = "participant does not belongs to owner"
        self.__participant_not_verified = "participant wasn't verified"
        self.__columns_missing = "some columns missing"

    def get_participants_from_excel(self, participants_file: UploadFile) -> list[dict]:
        contents = participants_file.file.read()
        df = pd.read_excel(BytesIO(contents), engine="openpyxl", skiprows=[1])

        required_columns = {"Имя", "Фамилия", "Отчество", "Дата рождения", "Email", "Регион"}
        if not required_columns.issubset(df.columns):
            raise ValueError(self.__columns_missing)

        participants_list = df.to_dict(orient="records")

        return participants_list

    def get_by_email_or_raise_if_not_found(self, email: EmailStr):
        participant_db = get_participant_by_email_db(self.__db, email)
        self.raise_exception_if_not_found(participant_db)
        return participant_db

    def get_by_id_or_raise_if_not_found(self, participant_id: int) -> Participant:
        participant_db = get_participant_by_id_db(self.__db, participant_id)
        self.raise_exception_if_not_found(participant_db)
        return participant_db

    def get_by_id(self, participant_id: int) -> Participant | None:
        participant_db = get_participant_by_id_db(self.__db, participant_id)
        return participant_db

    def list_by_owner(
        self, offset: int, limit: int, user_id: int
    ) -> list[ParticipantGetSchema]:
        participants_db = get_participants_by_owner_db(
            self.__db, offset, limit, user_id
        )
        participants = [
            ParticipantGetSchema.from_orm(participant_db)
            for participant_db in participants_db
        ]
        return participants

    def list_all(self, offset: int, limit: int) -> list[ParticipantGetSchema]:
        """Все участники системы — для администратора с адреса полного доступа."""
        participants_db = get_participants_db(self.__db, offset, limit)
        participants = [
            ParticipantGetSchema.from_orm(participant_db)
            for participant_db in participants_db
        ]
        return participants

    def get_participant_stats(
        self, participant_id: int
    ) -> dict[str, str]:
        participant_db = get_participant_stats_db(self.__db, participant_id)
        if not participant_db:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail={"error": self.__participant_not_found_error},
            )
        return participant_db

    def get_participant_by_name(
        self, user_id: int, name: str, offset: int, limit: int
    ) -> list[ParticipantGetSchema]:
        participants_db = get_participant_by_name_db(
            self.__db, name, offset, limit, user_id
        )
        participants = [
            ParticipantGetSchema.from_orm(participant_db)
            for participant_db in participants_db
        ]
        return participants
    
    def get_participants_in_system(
        self, name: str, offset: int, limit: int, user_id: int | None = None
    ) -> list[ParticipantSearchResultSchema]:
        participants_db = get_participant_by_name_db(
            self.__db, name, offset, limit, user_id
        )
        participants = [
            ParticipantSearchResultSchema.from_orm(participant_db)
            for participant_db in participants_db
        ]
        return participants

    def get_participants_in_team(self, team_id: int, name: str, offset: int, limit: int) -> list[ParticipantSearchResultSchema]:
        participants_db = get_participant_by_name_and_team_id_db(
            self.__db, team_id, name, offset, limit
        )
        participants = [
            ParticipantSearchResultSchema.from_orm(participant_db)
            for participant_db in participants_db
        ]
        return participants

    async def create(
        self, participant_data: str, creator_id, photo: UploadFile, background_tasks: BackgroundTasks
    ):
        participant = base_mapper.str_to_schema(participant_data, ParticipantCreateSchema)

        participant_db = get_participant_by_email_db(self.__db, participant.email)
        if participant_db:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail={"error": self.__email_taken_error},
            )

        photo_path = await self.__save_photo(photo, background_tasks)
        create_participant_db(self.__db, participant, photo_path, creator_id)

    def read_by_email(self, email: EmailStr) -> ParticipantGetSchema | None:
        participant_db = get_participant_by_email_db(self.__db, email)
        if participant_db:
            return ParticipantGetSchema.from_orm(participant_db)

    def hide(self, participant_db: type(Participant)):
        hide_participant_db(self.__db, participant_db)

    async def update(
        self,
        participant_db: type(Participant),
        participant_data: ParticipantUpdateSchema,
        photo: UploadFile,
        background_tasks: BackgroundTasks,
    ):
        photo_path = await self.__save_photo(photo, background_tasks)
        update_participant_db(self.__db, participant_db, participant_data, photo_path)

    def raise_exception_if_owner_wrong(
        self,
        participant_db: type(Participant),
        user_db: type(User),
        foreign_access: bool = False,
    ):
        # foreign_access — администратор с адреса полного доступа:
        # ему разрешены чужие участники; без него админ видит и
        # редактирует только собственные записи
        is_owner = participant_db.creator_id == user_db.id
        is_admin_full = user_db.role == UserRole.admin and foreign_access
        if not is_owner and not is_admin_full:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail={"error": self.__wrong_participant_owner_error},
            )

    def raise_exception_if_email_taken(self, participant_db: type(Participant)):
        if participant_db:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail={"error": self.__email_taken_error},
            )

    def raise_exception_if_not_found(self, participant: Participant | None):
        if participant is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail={"error": self.__participant_not_found_error},
            )

    async def __save_photo(self, photo: UploadFile, background_tasks: BackgroundTasks):
        photo_path = None
        if photo:
            file_manager = FileManager()
            await file_manager.get_file_info(photo)
            file_manager.validate_file_extension(
                photo.filename, FileExtensions.IMG.value
            )
            file_manager.validate_file_size(FileSizeLimitBytes.IMG_limit.value)
            photo_path = file_manager.save_file(
                FileSavePath.IMG.value, background_tasks
            )

        return photo_path
    
    def verify_email(self, participant_id: int):
        participant_db = self.get_by_id_or_raise_if_not_found(participant_id)
        set_is_verified_db(self.__db, participant_db)

    def get_is_verified(self, participant_id: int):
        return get_is_verified(self.__db, participant_id)

    def get_not_verified(self):
        participants = get_not_verified(self.__db)
        emails = [participant.email for participant in participants]
        get_full_names = [GetParticipantFullName.from_orm(participant) for participant in participants]
        full_names = [f"{get.first_name} {get.second_name} {get.third_name}" for get in get_full_names]
        return list(zip(emails, full_names))

    def raise_exception_if_not_verified(self, participant_id: int):
        is_verified = get_is_verified(self.__db, participant_id)

        if not is_verified:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail={"error": self.__participant_not_verified}
            )

    def check_email(self, email: str):
        participant_db = get_participant_by_email_db(self.__db, email)
        return True if participant_db else False

    def prepare_participant_data(self, participant):
        df = pd.DataFrame([participant])
        df = df.rename(
            columns={
                "Email": "email",
                "Имя": "first_name",
                "Фамилия": "second_name",
                "Отчество": "third_name",
                "Регион": "region",
                "Дата рождения": "birth_date",
            }
        )

        df["birth_date"] = pd.to_datetime(df["birth_date"], dayfirst=True).dt.strftime("%Y-%m-%dT%H:%M:%S.%fZ")

        json_data = df.to_dict(orient="records")

        return json.dumps(json_data[0])
