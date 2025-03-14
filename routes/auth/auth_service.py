from datetime import datetime, timedelta

from sqlalchemy.ext.asyncio import AsyncSession
from starlette.responses import Response

from config import get_settings
from db.schemas.user.user_login import UserLoginSchema
from managers.cypher_manager import CypherManager
from managers.reset_token_manager import ResetTokenManager
from managers.token import TokenManager
from managers.user import UserManager

settings = get_settings()


class AuthService:
    def __init__(self, db: AsyncSession):
        self.__db = db
        self.__user_manager = UserManager(self.__db)
        self.__token_manager = TokenManager(self.__db)
        self.__cypher_manager = CypherManager()

        self.__logged_in_message = "logged in"
        self.__logged_out_message = "logged out"
        self.__authenticated = "authenticated"
        self.__password_reset = "password was reset"

    async def login(self, response: Response, user_login: UserLoginSchema) -> dict[str, str]:
        user_db = await self.__user_manager.get_user_by_email_or_raise_if_not_found(
            user_login.email
        )
        self.__user_manager.raise_exception_if_user_is_not_approved(user_db.is_approved)

        # user_login.password = self.__cypher_manager.decrypt_password(
        #     user_login.password
        # )
        # self.__user_manager.check_user_password(user_db, user_login.password)

        await self.__create_jwt(response, user_db.id, user_db.role)

        return {"message": self.__logged_in_message}

    async def login_by_token(self, response: Response, token: str) -> dict[str, str]:
        reset_token_manager = ResetTokenManager(self.__db)

        user_id, token_id = await reset_token_manager.validate_reset_token(token)
        user = await self.__user_manager.get_user_by_id_or_raise_if_not_found(user_id)

        await self.__create_jwt(response, user_id, user.role)
        await reset_token_manager.delete_users_token(user_id)

        return {"message": self.__logged_in_message}

    async def logout(self, response: Response, token: str) -> dict[str, str]:
        response.delete_cookie(key="Authorization")
        await self.__token_manager.decode_token(token, response)
        token_db = await self.__token_manager.get_or_raise_if_not_found(response, token)
        await self.__token_manager.delete_token_from_db(token_db)
        return {"message": self.__logged_out_message}

    async def authenticate(self, response: Response, token: str):
        await self.__token_manager.decode_token(token, response)
        return {"message": self.__authenticated}

    async def reset_password(
        self, reset_token: str, new_password: str, new_password_retyped: str
    ):
        reset_token_manager = ResetTokenManager(self.__db)
        user_id, token_id = await reset_token_manager.validate_reset_token(reset_token)

        await self.__user_manager.create_new_password(
            user_id, new_password, new_password_retyped
        )

        await reset_token_manager.delete_users_token(user_id)
        return {"message": self.__password_reset}

    async def __create_jwt(
        self,
        response: Response,
        user_id: int,
        user_role: str,
    ):
        token = await self.__token_manager.generate_token(user_id, user_role)
        expires = datetime.utcnow() + timedelta(
            days=settings.jwt_token_expiration_time_days + 1
        )
        response.set_cookie(
            key="Authorization",
            value=f"Bearer {token}",
            httponly=True,
            samesite="lax",
            secure=False,
            expires=expires.strftime("%a, %d %b %Y %H:%M:%S GMT"),
        )
