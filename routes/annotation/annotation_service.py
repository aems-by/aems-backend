from sqlalchemy.ext.asyncio import AsyncSession
from starlette.responses import Response

from db.crud.annotation.annotation import get_annotations_db
from db.schemas.annotation.annotation_create import AnnotationCreateSchema
from db.schemas.annotation.annotation_delete import AnnotationDeleteSchema
from db.schemas.annotation.annotation_get import AnnotationGetSchema
from db.schemas.annotation.annotation_update import AnnotationUpdateSchema
from managers.annotation_manager import AnnotationManager
from managers.token import TokenManager
from managers.user import UserManager


class AnnotationService:
    def __init__(self, db: AsyncSession):
        self.__db = db

        self.__user_manager = UserManager(db)
        self.__token_manager = TokenManager(db)
        self.__annotation_manager = AnnotationManager(db)

        self.__annotation_created_message = "annotation created"
        self.__annotation_updated_message = "annotation updated"
        self.__annotation_deleted_message = "annotation deleted"

    async def get_annotations(self, offset: int, limit: int) -> list[AnnotationGetSchema]:
        nominations_db = await get_annotations_db(self.__db, offset, limit)
        return [AnnotationGetSchema.model_validate(nomination_db) for nomination_db in nominations_db]

    async def create_annotation(
        self, response: Response, token: str, annotation_data: AnnotationCreateSchema
    ):
        decoded_token = await self.__token_manager.decode_token(token, response)
        await self.__user_manager.raise_exception_if_user_is_not_admin(decoded_token.role)

        annotation_db = await self.__annotation_manager.get_by_text(annotation_data.text)
        await self.__annotation_manager.raise_exception_if_text_taken(annotation_db)
        await self.__annotation_manager.create(decoded_token.user_id, annotation_data)
        return {"message": self.__annotation_created_message}

    async def update_annotation(
        self, response: Response, token: str, annotation_data: AnnotationUpdateSchema
    ):
        decoded_token = await self.__token_manager.decode_token(token, response)
        await self.__user_manager.raise_exception_if_user_is_not_admin(decoded_token.role)

        annotation_db = await self.__annotation_manager.get_by_id_and_user_id(
            annotation_data.id, decoded_token.user_id
        )
        await self.__annotation_manager.raise_exception_if_not_found(annotation_db)

        annotation_with_new_text_db = await self.__annotation_manager.get_by_text(
            annotation_data.new_text
        )
        await self.__annotation_manager.raise_exception_if_text_taken(
            annotation_with_new_text_db
        )
        await self.__annotation_manager.update(annotation_db, annotation_data)
        return {"message": self.__annotation_updated_message}

    async def delete_annotation(
        self, response: Response, token: str, annotation_data: AnnotationDeleteSchema
    ):
        decoded_token = await self.__token_manager.decode_token(token, response)
        await self.__user_manager.raise_exception_if_user_is_not_admin(decoded_token.role)

        annotation_db = await self.__annotation_manager.get_by_id_and_user_id(
            annotation_data.id, decoded_token.user_id
        )
        await self.__annotation_manager.raise_exception_if_not_found(annotation_db)

        await self.__annotation_manager.delete(annotation_db)
        return {"message": self.__annotation_deleted_message}
