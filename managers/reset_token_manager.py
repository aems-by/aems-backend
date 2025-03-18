import datetime

import jwt
from fastapi import HTTPException
from passlib.context import CryptContext
from sqlalchemy.ext.asyncio import AsyncSession
from starlette import status

from config import get_settings
from db.crud.reset_token.reset_token import (
    create_reset_token_db,
    delete_reset_token_db,
    delete_users_reset_tokens_db,
    get_reset_token_by_user_id_db,
)
from db.models.reset_token import ResetToken
from db.schemas.reset_token.reset_token_decoded_schema import ResetTokenDecodedSchema
from managers.user import UserManager


settings = get_settings()


class ResetTokenManager:
    def __init__(self, db: AsyncSession):
        self.__db = db
        self.__user_manager = UserManager(db)
        self.__pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

        self.__invalid_token_error = "token is invalid"
        self.__token_expired_error = "token is expired"
        self.__token_signature_error = "token has invalid signature"
        self.__hash_wrong = "hash verification failed"
        self.__token_not_found = "token wasn't found"

    async def create_reset_token(self, user_email: str):
        user = await self.__user_manager.get_user_by_email_or_raise_if_not_found(user_email)

        to_encode = {
            "user_id": user.id,
            "exp": datetime.datetime.now(tz=datetime.timezone.utc)
            + datetime.timedelta(days=settings.reset_token_expiration_time_days),
        }
        token = jwt.encode(
            payload=to_encode,
            key=settings.jwt_token_secret,
            algorithm=settings.jwt_algorithm,
        )
        hashed_token = self.__hash_token(token)

        await create_reset_token_db(self.__db, hashed_token, user.id)
        return token

    async def validate_reset_token(self, token: str):
        user_id = self.__decode_token(token)
        token_db = await get_reset_token_by_user_id_db(self.__db, user_id)

        self.__raise_exception_if_token_not_found(token_db)
        is_valid = self.__pwd_context.verify(token, token_db.reset_token)

        if not is_valid:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail={"error": self.__hash_wrong},
            )

        return user_id, token_db.id

    async def decode_expired_token(self, token: str):
        decoded = jwt.decode(
            token,
            key=settings.jwt_token_secret,
            algorithms=[settings.jwt_algorithm],
            options={"verify_signature": False},
        )
        token_db = await get_reset_token_by_user_id_db(self.__db, decoded["user_id"])
        self.__raise_exception_if_token_not_found(token_db)

        return decoded["user_id"]

    async def delete_reset_token(self, token_id: int):
        await delete_reset_token_db(self.__db, token_id)

    async def delete_users_token(self, user_id: int):
        await delete_users_reset_tokens_db(self.__db, user_id)

    def __decode_token(self, token: str):
        try:
            decoded = jwt.decode(
                token,
                key=settings.jwt_token_secret,
                algorithms=[settings.jwt_algorithm],
            )
        except jwt.exceptions.ExpiredSignatureError:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail={"error": self.__token_expired_error},
            )
        except jwt.InvalidSignatureError:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail={"error": self.__token_signature_error},
            )
        except jwt.DecodeError:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail={"error": self.__invalid_token_error},
            )

        decoded = ResetTokenDecodedSchema(**decoded)
        return decoded.user_id

    def __hash_token(self, token: str):
        pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")
        return pwd_context.hash(token)

    def __raise_exception_if_token_not_found(self, token_db: ResetToken):
        if not token_db:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail={"error": self.__token_not_found},
            )
