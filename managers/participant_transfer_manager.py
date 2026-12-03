"""Передача участника другому пользователю.

Сценарий (три шага, см. routes/participant/participants.py):

1. ``start_transfer`` — отправитель вводит почту получателя; система
   проверяет, что пользователь существует, создаёт одноразовый код и
   отправляет его письмом отправителю.
2. ``verify_code`` — отправитель вводит код; код подтверждается и
   помечается как использованный (одноразовость), но передача ещё не
   выполняется — фронт спрашивает «вы уверены?».
3. ``confirm_transfer`` — после подтверждения участник переходит к
   получателю, отправитель получает уведомление, получателю уходит
   письмо-уведомление.
"""

from datetime import datetime, timedelta
import secrets

from fastapi import HTTPException
from passlib.context import CryptContext
from sqlalchemy.orm import Session
from starlette import status

from db.crud.participant_transfer.participant_transfer import (
    create_transfer_code_db,
    delete_transfer_code_db,
    get_transfer_code_db,
    mark_transfer_code_verified_db,
    update_transfer_code_attempts_db,
)
from db.crud.participant.participant import get_participant_by_id_db
from db.crud.user.user import get_user_by_email_db, get_user_by_id_db
from db.models.participant import Participant
from db.models.user import User


class ParticipantTransferManager:
    """Генерация, проверка и применение одноразового кода передачи."""

    CODE_TTL_MINUTES = 15
    MAX_ATTEMPTS = 5
    RESEND_INTERVAL_SECONDS = 60
    CODE_LENGTH = 6

    def __init__(self, db: Session):
        self.__db = db
        self.__pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

        self.__participant_not_found_error = "participant does not exist"
        self.__recipient_not_found_error = "recipient user does not exist"
        self.__recipient_is_sender_error = "recipient is the current user"
        self.__recipient_blocked_error = "recipient user is blocked"
        self.__not_owner_error = "participant does not belongs to owner"
        self.__code_not_found_error = "verification code not found"
        self.__code_expired_error = "verification code expired"
        self.__invalid_code_error = "invalid verification code"
        self.__too_many_attempts_error = "too many attempts"
        self.__code_sent_recently_error = "code was sent recently"
        self.__code_not_verified_error = "code is not verified"

    # --- шаг 1: проверка получателя и создание кода ------------------------

    def resolve_recipient(self, sender_id: int, recipient_email: str) -> User:
        """Проверяет, что получатель существует и годится для передачи."""
        recipient_db = get_user_by_email_db(self.__db, recipient_email.strip())
        if not recipient_db:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail={"error": self.__recipient_not_found_error},
            )
        if recipient_db.id == sender_id:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail={"error": self.__recipient_is_sender_error},
            )
        if recipient_db.is_blocked:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail={"error": self.__recipient_blocked_error},
            )
        return recipient_db

    def create_code(
        self, participant_id: int, sender_id: int, recipient_id: int
    ) -> str:
        """Создаёт новый одноразовый код передачи, возвращает его."""
        existing = get_transfer_code_db(self.__db, participant_id, sender_id)
        if existing:
            elapsed = datetime.utcnow() - existing.created_at
            if elapsed.total_seconds() < self.RESEND_INTERVAL_SECONDS:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail={"error": self.__code_sent_recently_error},
                )

        code = "".join(
            secrets.choice("0123456789") for _ in range(self.CODE_LENGTH)
        )
        expires_at = datetime.utcnow() + timedelta(minutes=self.CODE_TTL_MINUTES)
        create_transfer_code_db(
            self.__db,
            participant_id,
            sender_id,
            recipient_id,
            self.__pwd_context.hash(code),
            expires_at,
        )
        return code

    # --- шаг 2: проверка введённого кода -----------------------------------

    def verify_code(self, participant_id: int, sender_id: int, code: str):
        """Подтверждает код (одноразово) и запоминает согласие отправителя."""
        code_db = get_transfer_code_db(self.__db, participant_id, sender_id)
        if not code_db:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail={"error": self.__code_not_found_error},
            )

        if code_db.expires_at < datetime.utcnow():
            delete_transfer_code_db(self.__db, code_db.id)
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail={"error": self.__code_expired_error},
            )

        if code_db.attempts >= self.MAX_ATTEMPTS:
            delete_transfer_code_db(self.__db, code_db.id)
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail={"error": self.__too_many_attempts_error},
            )

        if not self.__pwd_context.verify(code, code_db.code_hash):
            update_transfer_code_attempts_db(
                self.__db, code_db.id, code_db.attempts + 1
            )
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail={"error": self.__invalid_code_error},
            )

        mark_transfer_code_verified_db(self.__db, code_db.id)

    # --- шаг 3: фактическая передача ---------------------------------------

    def transfer(self, participant_id: int, sender_id: int) -> tuple[Participant, User]:
        """Передаёт участника получателю. Возвращает (участник, получатель)."""
        code_db = get_transfer_code_db(self.__db, participant_id, sender_id)
        if not code_db:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail={"error": self.__code_not_found_error},
            )
        if not code_db.verified_at:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail={"error": self.__code_not_verified_error},
            )

        participant_db = get_participant_by_id_db(self.__db, participant_id)
        if not participant_db:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail={"error": self.__participant_not_found_error},
            )
        # между вводом кода и подтверждением запись могли передать/удалить
        if participant_db.creator_id != sender_id:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail={"error": self.__not_owner_error},
            )

        recipient_db = get_user_by_id_db(self.__db, code_db.recipient_id)
        if not recipient_db or recipient_db.is_blocked:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail={"error": self.__recipient_blocked_error},
            )

        participant_db.creator_id = recipient_db.id
        self.__db.commit()
        self.__db.refresh(participant_db)

        # одноразовость: код использован
        delete_transfer_code_db(self.__db, code_db.id)
        return participant_db, recipient_db
