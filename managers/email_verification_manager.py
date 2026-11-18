import secrets
from datetime import datetime, timedelta

from fastapi import HTTPException
from passlib.context import CryptContext
from sqlalchemy.orm import Session
from starlette import status

from db.crud.email_verification_code.email_verification_code import (
    create_email_verification_code_db,
    delete_email_verification_code_by_user_id_db,
    get_email_verification_code_by_user_id_db,
    update_email_verification_code_attempts_db,
)
from db.models.user import User


class EmailVerificationManager:
    """Генерация и проверка одноразового кода подтверждения почты."""

    CODE_TTL_MINUTES = 15
    MAX_ATTEMPTS = 5
    RESEND_INTERVAL_SECONDS = 60
    CODE_LENGTH = 6

    def __init__(self, db: Session):
        self.__db = db
        self.__pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

        self.__code_not_found_error = "verification code not found"
        self.__code_expired_error = "verification code expired"
        self.__invalid_code_error = "invalid verification code"
        self.__too_many_attempts_error = "too many attempts"
        self.__code_sent_recently_error = "code was sent recently"

    def create_code(self, user_id: int) -> str:
        """Создаёт новый одноразовый код для пользователя, возвращает его."""
        code = "".join(secrets.choice("0123456789") for _ in range(self.CODE_LENGTH))
        expires_at = datetime.utcnow() + timedelta(minutes=self.CODE_TTL_MINUTES)
        create_email_verification_code_db(
            self.__db, user_id, self.__pwd_context.hash(code), expires_at
        )
        return code

    def verify_code(self, user_db: User, code: str):
        """Проверяет код и помечает почту пользователя подтверждённой."""
        code_db = get_email_verification_code_by_user_id_db(self.__db, user_db.id)

        if not code_db:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail={"error": self.__code_not_found_error},
            )

        if code_db.expires_at < datetime.utcnow():
            delete_email_verification_code_by_user_id_db(self.__db, user_db.id)
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail={"error": self.__code_expired_error},
            )

        if code_db.attempts >= self.MAX_ATTEMPTS:
            delete_email_verification_code_by_user_id_db(self.__db, user_db.id)
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail={"error": self.__too_many_attempts_error},
            )

        if not self.__pwd_context.verify(code, code_db.code_hash):
            update_email_verification_code_attempts_db(
                self.__db, code_db.id, code_db.attempts + 1
            )
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail={"error": self.__invalid_code_error},
            )

        # код сработал — одноразовость: удаляем и подтверждаем почту
        delete_email_verification_code_by_user_id_db(self.__db, user_db.id)
        # Система одобрения администратором отключена: подтверждение почты
        # открывает полный доступ (в том числе для ранее созданных
        # «неодобренных» учётных записей).
        self.__db.query(User).filter(User.id == user_db.id).update(
            {"email_verified": True, "is_approved": True}
        )
        self.__db.commit()

    def ensure_resend_allowed(self, user_id: int):
        """Ограничивает повторную отправку кода (анти-спам)."""
        code_db = get_email_verification_code_by_user_id_db(self.__db, user_id)
        if not code_db:
            return

        elapsed = datetime.utcnow() - code_db.created_at
        if elapsed.total_seconds() < self.RESEND_INTERVAL_SECONDS:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail={"error": self.__code_sent_recently_error},
            )
