from tokenize import Token
from db.models.event import Event
from db.models.nomination import Nomination
from managers.event import EventManager
from managers.nomination import NominationManager
from managers.token import TokenManager
from starlette.responses import Response
from sqlalchemy.orm import Session

from fastapi import BackgroundTasks, HTTPException
from starlette import status

from managers.participant import ParticipantManager
from managers.reset_token_manager import ResetTokenManager
from managers.system_notice_manager import SystemNoticeManager
from managers.user import UserManager

from managers.verification_token_manager import VerificationTokenManager
from db.schemas.user.user_role import UserRole

import asyncio
from utils.ip_access import has_foreign_access


class SystemNoticeService:

    def __init__(self, db: Session = None):
        self.__db = db
        self.__system_notice_manager = SystemNoticeManager(db)
        self.__token_manager = TokenManager(db)
        self.__user_manager = UserManager(db)

        self.__confirmation_message = "confirmation message sent"

    def __require_valid_session(self, response: Response, token: str):
        """Проверяет, что запрос сделан залогиненным пользователем."""
        return self.__token_manager.decode_token(token, response)

    def __require_admin(self, response: Response, token: str):
        """Проверяет, что запрос сделан одобренным администратором."""
        decoded_token = self.__token_manager.decode_token(token, response)
        self.__user_manager.raise_exception_if_user_is_not_admin(decoded_token.role)
        return decoded_token

    def __require_staff(self, response: Response, token: str):
        """Рассылки писем участникам — только сотрудникам портала.

        Одной проверки «пользователь залогинен» мало: любой участник
        смог бы слать письма на чужие адреса (email-бомбинг) — раньше
        здесь стояла только session-проверка.
        """
        decoded_token = self.__token_manager.decode_token(token, response)
        if decoded_token.role not in (
            UserRole.admin,
            UserRole.judge,
            UserRole.specialist,
        ):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail={"error": "access denied"},
            )
        return decoded_token

    async def send_user_registration_notice(
        self, response: Response, token: str, user_email: str
    ):
        self.__require_admin(response, token)
        await self.__system_notice_manager.send_user_registration_notice(user_email)
        return {"message": self.__confirmation_message}

    async def __send_participant_notice(
        self, participant_email: str, user_full_name: str
    ):
        verification_token_manager = VerificationTokenManager(self.__db)
        token_model = verification_token_manager.create_verification_token(
            participant_email
        )

        await self.__system_notice_manager.send_participant_registration_notice(
            participant_email, user_full_name, token_model
        )

    async def send_participant_registration_notice(
        self, response: Response, token: str, participant_email: str, user_full_name: str
    ):
        self.__require_staff(response, token)
        await self.__send_participant_notice(participant_email, user_full_name)
        return {"message": self.__confirmation_message}

    async def regenerate_token(self, token: str, response: Response):
        await self.__system_notice_manager.regenerate_token(token, response)
        return {"message": self.__confirmation_message}

    async def send_judge_added_notice(
        self,
        response: Response,
        token: str,
        judges_ids: list[int],
        user_full_name: str,
        event_name: str,
        event_id: int,
        nomination_name: str,
    ):
        self.__require_staff(response, token)
        await self.__system_notice_manager.send_judge_added_notice(
            judges_ids, user_full_name, event_name, event_id, nomination_name
        )
        return {"message": self.__confirmation_message}

    async def send_user_password_changed_notice(
        self, response: Response, token: str, user_email: str
    ):
        self.__require_admin(response, token)
        await self.__system_notice_manager.send_user_password_changed_notice(user_email)
        return {"message": self.__confirmation_message}

    async def send_reset_password_link(self, user_email: str):
        reset_token_manager = ResetTokenManager(self.__db)
        try:
            token = reset_token_manager.create_reset_token(user_email)
        except HTTPException as exc:
            # не раскрываем, существует ли почта (защита от перебора
            # пользователей): ответ такой же, как для существующего
            if exc.status_code == status.HTTP_404_NOT_FOUND:
                return {"message": self.__confirmation_message}
            raise

        await self.__system_notice_manager.send_reset_password_link(user_email, token)
        return {"message": self.__confirmation_message}

    async def send_verification_notice(
        self, response: Response, token: str, background_tasks: BackgroundTasks
    ):
        self.__require_admin(response, token)
        manager = ParticipantManager(self.__db)
        data = manager.get_not_verified()
        for email, full_name in data:
            background_tasks.add_task(self.__send_participant_notice, email, full_name)

    async def send_certificates(
        self, token: str, response: Response, event_id: int, nomination_id: int, background_tasks: BackgroundTasks
    ):
        token_manager = TokenManager(self.__db)
        event_manager = EventManager(self.__db)
        nomination_manager = NominationManager(self.__db)

        decoded_token = token_manager.decode_token(token, response)
        event_db = event_manager.get_by_id_or_raise_if_not_found(event_id)
        event_manager.raise_exception_if_user_not_judge_or_owner(
            event_db,
            decoded_token.user_id,
            has_foreign_access(None, decoded_token.role),
        )
        nomination_db = nomination_manager.get_by_id_or_raise_exception_if_not_found(nomination_id)

        return await self.__system_notice_manager.send_certificates(
            event_db, nomination_db, background_tasks
        )

    async def send_general_mail(
        self, response: Response, token: str, message_text: str, background_tasks: BackgroundTasks
    ):
        self.__require_admin(response, token)
        await self.__system_notice_manager.send_general_message(message_text, background_tasks)
        return {"message": self.__confirmation_message}
    
    async def send_nomination_event_registration_mail(
        self, response: Response, token: str, participant_id: int, event_id: int, nomination_id: int
    ):
        self.__require_staff(response, token)
        nomination_manager = NominationManager(self.__db)
        event_manager = EventManager(self.__db)
        participant_manager = ParticipantManager(self.__db)
        participant = participant_manager.get_by_id_or_raise_if_not_found(participant_id)
        nomination = nomination_manager.get_by_id_or_raise_exception_if_not_found(nomination_id)
        event = event_manager.get_by_id_or_raise_if_not_found(event_id)

        return await self.__system_notice_manager.send_nomination_event_registration_notice(participant.email, event.name, nomination.name)