import secrets
import datetime

import dateutil
import jwt
from fastapi import HTTPException
from passlib.context import CryptContext
from sqlalchemy.ext.asyncio import AsyncSession
from starlette import status

from config import get_settings
from db.crud.verification_token.verification_token import (
    create_verification_token_db,
    delete_verification_token_db,
    delete_participants_verification_tokens_db,
    get_verification_token_by_participant_id_db,
)
from db.models.verification_token import VerificationToken
from db.schemas.verification_token.verification_token_decoded_schema import VerificationTokenDecodedSchema
from managers.participant import ParticipantManager


settings = get_settings()


class VerificationTokenManager:
    def __init__(self, db: AsyncSession):
        self.__db = db
        self.__participant_manager = ParticipantManager(db)
        self.__pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

        self.__invalid_token_error = "token is invalid"
        self.__token_expired_error = "token is expired"
        self.__token_signature_error = "token has invalid signature"
        self.__hash_wrong = "hash verification failed"
        self.__token_not_found = "token wasn't found"

    async def create_verification_token(self, participant_email: str):
        participant = await self.__participant_manager.get_by_email_or_raise_if_not_found(participant_email)

        to_encode = {
            "participant_id": participant.id,
            "exp": datetime.datetime.now(tz=datetime.timezone.utc)
            + datetime.timedelta(days=settings.verification_token_expiration_time_days),
        }
        token = jwt.encode(
            payload=to_encode,
            key=settings.jwt_token_secret,
            algorithm=settings.jwt_algorithm,
        )
        hashed_token = self.__hash_token(token)

        await create_verification_token_db(self.__db, hashed_token, participant.id)
        return token

    async def validate_verification_token(self, token: str):
        participant_id = self.__decode_token(token)
        token_db = await get_verification_token_by_participant_id_db(self.__db, participant_id)

        self.__raise_exception_if_token_not_found(token_db)
        is_valid = self.__pwd_context.verify(token, token_db.verification_token)

        if not is_valid:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail={"error": self.__hash_wrong},
            )

        return participant_id, token_db.id

    async def decode_expired_token(self, token: str):
        decoded = jwt.decode(
            token,
            key=settings.jwt_token_secret,
            algorithms=[settings.jwt_algorithm],
            options={"verify_signature": False},
        )
        token_db = await get_verification_token_by_participant_id_db(self.__db, decoded["participant_id"])
        self.__raise_exception_if_token_not_found(token_db)

        return decoded["participant_id"]

    async def delete_verification_token(self, token_id: int):
        await delete_verification_token_db(self.__db, token_id)

    async def delete_participants_token(self, participant_id: int):
        await delete_participants_verification_tokens_db(self.__db, participant_id)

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

        decoded = VerificationTokenDecodedSchema(**decoded)
        return decoded.participant_id

    def __hash_token(self, token: str):
        pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")
        return pwd_context.hash(token)

    def __raise_exception_if_token_not_found(self, token_db: VerificationToken):
        if not token_db:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail={"error": self.__token_not_found},
            )
