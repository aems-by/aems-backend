import builtins

from sqlalchemy.ext.asyncio import AsyncSession
from starlette.responses import Response

from db.crud.organizer.organizer import get_organizer_by_name_db
from db.schemas.organizer.organizer_create import OrganizerCreateSchema
from db.schemas.user.edit_profile import EditProfileSchema
from db.schemas.user.edit_user import EditUserSchema
from db.schemas.user.register import UserRegisterSchema
from db.schemas.user.user import UserSchema
from db.schemas.user.user_create import UserCreateSchema
from db.schemas.user.user_get import UserGetSchema
from db.schemas.user.user_full_name import UserFullNameSchema
from managers.organizer import OrganizerManager
from managers.token import TokenManager
from managers.user import UserManager


class UsersService:

    def __init__(self, db: AsyncSession):
        self.__db = db
        self.__user_manager = UserManager(self.__db)
        self.__token_manager = TokenManager(self.__db)
        self.__organizer_manager = OrganizerManager(self.__db)

        self.__user_created_message = "user created"
        self.__profile_updated_message = "profile updated"
        self.__user_data_updated_message = "user data updated"
        self.__user_deleted_message = "user deleted"

    async def create_user(
        self, response: Response, user: UserCreateSchema, token: str
    ) -> dict[str, str]:
        decoded_token = await self.__token_manager.decode_token(token, response)
        self.__user_manager.raise_exception_if_user_is_not_admin(decoded_token.role)
        self.__user_manager.create_user(user)
        await self.__user_manager.raise_exception_if_user_is_not_admin(decoded_token.role)
        await self.__user_manager.create_user(user)
        
        organizer_db = await get_organizer_by_name_db(self.__db, user.educational_institution)
        if not organizer_db:
            organizer_schema = OrganizerCreateSchema(name=user.educational_institution)
            await self.__organizer_manager.create(organizer_schema)

        return {"message": self.__user_created_message}

    async def register(self, user: UserRegisterSchema) -> dict[str, str]:
        await self.__user_manager.create_user(user)
        return {"message": self.__user_created_message}
    
    def check_email(self, email: str):
        return self.__user_manager.check_email(email)

    async def get_user_data(self, response: Response, token: str) -> UserGetSchema:
        decoded_token = await self.__token_manager.decode_token(token, response)

        user_db = await self.__user_manager.get_user_by_id_or_raise_if_not_found(
            decoded_token.user_id
        )
        await self.__token_manager.get_or_raise_if_not_found(response, token)
        return user_db

    async def list(
        self, response: Response, token: str, offset: int, limit: int, is_approved: bool
    ) -> list[UserGetSchema]:
        decoded_token = await self.__token_manager.decode_token(token, response)
        self.__user_manager.raise_exception_if_user_is_not_admin(decoded_token.role)

        return await self.__user_manager.list(offset, limit, is_approved)

    async def get_judges(self, response: Response, token: str, offset: int, limit: int) -> builtins.list[UserGetSchema]:
        decoded_token = await self.__token_manager.decode_token(token, response)
        self.__user_manager.raise_exception_if_user_is_not_admin(decoded_token.role)

        return self.__user_manager.get_judges(offset, limit)

    async def get_users_by_name(
        self, response: Response, token: str, name: str, offset: int, limit: int
    ) -> builtins.list[UserSchema]:
        decoded_token = await self.__token_manager.decode_token(token, response)
        self.__user_manager.raise_exception_if_user_is_not_admin(decoded_token.role)

        return await self.__user_manager.get_users_by_name(name, offset, limit)

    async def get_judges_full_names_by_name_part(self, response: Response, token: str, name: str, offset: int, limit: int
    ) -> builtins.list[UserFullNameSchema]:
        await self.__token_manager.decode_token(token, response)
        return self.__user_manager.get_judges_full_names_by_name_part(name, offset, limit)
        return await self.__user_manager.get_judges_full_names_by_name_part(name, offset, limit)

    async def edit_profile(
        self, response: Response, token: str, user_data: EditProfileSchema
    ):
        decoded_token = await self.__token_manager.decode_token(token, response)
        await self.__user_manager.edit_profile(user_data, decoded_token.user_id)
        return {"message": self.__profile_updated_message}

    async def edit_user_data(
        self, response: Response, token: str, user_data: EditUserSchema, user_id: int
    ):
        decoded_token = await self.__token_manager.decode_token(token, response)
        user_db = await self.__user_manager.get_user_by_id_or_raise_if_not_found(
            decoded_token.user_id
        )
        self.__user_manager.raise_exception_if_user_is_not_admin(user_db.role)
        await self.__user_manager.edit_user_data(user_data, user_id)
        return {"message": self.__user_data_updated_message}

    async def approve_user_by_id(
        self, response: Response, token: str, user_id: int
    ):
        decoded_token = await self.__token_manager.decode_token(token, response)
        user_db = await self.__user_manager.get_user_by_id_or_raise_if_not_found(
            decoded_token.user_id
        )
        await self.__user_manager.raise_exception_if_user_is_not_admin(user_db.role)

        user_to_approve_db = await self.__user_manager.get_user_by_id_or_raise_if_not_found(user_id)
        self.__user_manager.raise_exception_if_user_is_approved(user_to_approve_db.is_approved)
        await self.__user_manager.raise_exception_if_user_is_approved(user_to_approve_db.is_approved)

        await self.__user_manager.approve_user_by_id(user_id)
        return {"message": self.__user_data_updated_message}

    async def get_user_by_id(self, response: Response, token: str, user_id: int):
        await self.__token_manager.decode_token(token, response)
        user_db = await self.__user_manager.get_user_by_id_or_raise_if_not_found(user_id)
        user = UserGetSchema(
            id=user_db.id,
            email=user_db.email,
            first_name=user_db.first_name,
            second_name=user_db.second_name,
            third_name=user_db.third_name,
            phone=user_db.phone,
            role=user_db.role,
            educational_institution=user_db.educational_institution,
        )
        return user

    async def delete_user_not_approved(
        self, response: Response, token: str, user_id: int
    ):
        decoded_token = await self.__token_manager.decode_token(token, response)
        user_db = await self.__user_manager.get_user_by_id_or_raise_if_not_found(
            decoded_token.user_id
        )
        await self.__user_manager.raise_exception_if_user_is_not_admin(user_db.role)

        user_to_delete_db = await self.__user_manager.get_user_by_id_or_raise_if_not_found(user_id)
        self.__user_manager.raise_exception_if_user_is_approved(user_to_delete_db.is_approved)
        await self.__user_manager.raise_exception_if_user_is_approved(user_to_delete_db.is_approved)
        await self.__user_manager.delete_user_not_approved(user_to_delete_db)
        return {"message": self.__user_deleted_message}
