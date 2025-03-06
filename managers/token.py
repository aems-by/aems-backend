import datetime
import time

import jwt
from fastapi import HTTPException
from jwt import DecodeError
from sqlalchemy.ext.asyncio import AsyncSession
from starlette import status
from starlette.responses import Response

from config import get_settings
from db.crud.token.token import save_token_db, delete_token_db, get_token_db
from db.models.token import Token
from db.schemas.token.token_decoded import TokenDecodedSchema


settings = get_settings()


class TokenManager:

    def __init__(self, db: AsyncSession):
        self.__db = db

        self.__jwt_token_expiration_time = settings.jwt_token_expiration_time_days
        self.__jwt_token_secret = settings.jwt_token_secret
        self.__jwt_algorithm = settings.jwt_algorithm

        self.__token_expired_error = "token expired, you are currently logged out"
        self.__token_signature_error = "token signature error, invalid token"
        self.__token_not_found_error = "token does not exist"
        self.__invalid_token_error = "token is invalid"

    async def save_token_db(self, token: str, user_id: int):
        await save_token_db(self.__db, token, user_id)

    async def delete_token_from_db(self, token_db: type(Token)):
        await delete_token_db(self.__db, token_db)

    async def get_or_raise_if_not_found(self, response: Response, token: str):
        token_db = await get_token_db(self.__db, token)
        if not token_db:
            response.delete_cookie(key="Authorization")
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                headers={"set-cookie": response.headers["set-cookie"]},
                detail={"error": self.__token_not_found_error},
            )
        return token_db

    async def generate_token(self, user_id: int, role: str) -> str:
        to_encode = {
            "user_id": user_id,
            "role": role,
            "exp": datetime.datetime.now(tz=datetime.timezone.utc)
            + datetime.timedelta(days=self.__jwt_token_expiration_time),
            "milliseconds": (round(time.time() * 1000) % 1000),
        }
        token = jwt.encode(
            payload=to_encode,
            key=self.__jwt_token_secret,
            algorithm=self.__jwt_algorithm,
        )
        await self.save_token_db(token, user_id)
        return token

    async def decode_token(self, token, response: Response) -> TokenDecodedSchema:
        token_db = await self.get_or_raise_if_not_found(response, token)
        try:
            decoded = jwt.decode(
                token, key=self.__jwt_token_secret, algorithms=[self.__jwt_algorithm]
            )
        except jwt.exceptions.ExpiredSignatureError:
            response.delete_cookie(key="Authorization")
            await delete_token_db(self.__db, token_db)
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail={"error": self.__token_expired_error},
                headers={"set-cookie": response.headers["set-cookie"]},
            )
        except jwt.InvalidSignatureError:
            response.delete_cookie(key="Authorization")
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail={"error": self.__token_signature_error},
                headers={"set-cookie": response.headers["set-cookie"]},
            )
        except DecodeError:
            response.delete_cookie(key="Authorization")
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail={"error": self.__invalid_token_error},
                headers={"set-cookie": response.headers["set-cookie"]},
            )

        decoded = TokenDecodedSchema(**decoded)
        return decoded
