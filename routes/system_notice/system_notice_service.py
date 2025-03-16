from tokenize import Token
from db.models.event import Event
from db.models.nomination import Nomination
from managers.event import EventManager
from managers.nomination import NominationManager
from managers.token import TokenManager
from starlette.responses import Response
from sqlalchemy.ext.asyncio import AsyncSession
from fastapi import BackgroundTasks

from fastapi import BackgroundTasks

from managers.participant import ParticipantManager
from managers.reset_token_manager import ResetTokenManager
from managers.system_notice_manager import SystemNoticeManager

from managers.verification_token_manager import VerificationTokenManager

import asyncio


class SystemNoticeService:

    def __init__(self, db: AsyncSession = None):
        self.__db = db
        self.__system_notice_manager = SystemNoticeManager(db)

        self.__confirmation_message = "confirmation message sent"

    async def send_user_registration_notice(self, user_email: str):
        await self.__system_notice_manager.send_user_registration_notice(user_email)
        return {"message": self.__confirmation_message}

    async def send_participant_registration_notice(
        self, participant_email: str, user_full_name: str
    ):
        verification_token_manager = VerificationTokenManager(self.__db)
        token = await verification_token_manager.create_verification_token(participant_email)
        
        await self.__system_notice_manager.send_participant_registration_notice(
            participant_email, user_full_name, token
        )
        return {"message": self.__confirmation_message}

    async def regenerate_token(self, token: str, response: Response):
        await self.__system_notice_manager.regenerate_token(token, response)
        return {"message": self.__confirmation_message}

    async def send_judge_added_notice(
        self, judges_ids: list[int], user_full_name: str, event_name: str, event_id: int, nomination_name: str
    ):
        await self.__system_notice_manager.send_judge_added_notice(
            judges_ids, user_full_name, event_name, event_id, nomination_name
        )
        return {"message": self.__confirmation_message}

    async def send_user_password_changed_notice(self, user_email: str):
        await self.__system_notice_manager.send_user_password_changed_notice(user_email)
        return {"message": self.__confirmation_message}

    async def send_reset_password_link(self, user_email: str):
        reset_token_manager = ResetTokenManager(self.__db)
        token = await reset_token_manager.create_reset_token(user_email)

        await self.__system_notice_manager.send_reset_password_link(user_email, token)
        return {"message": self.__confirmation_message}

    async def send_verification_notice(self, background_tasks: BackgroundTasks):
        manager = ParticipantManager(self.__db)
        data = await manager.get_not_verified()
        for email, full_name in data:
            background_tasks.add_task(self.send_participant_registration_notice, email, full_name)

    async def send_certificates(
        self, token: str, response: Response, event_id: int, nomination_id: int, background_tasks: BackgroundTasks
    ):
        token_manager = TokenManager(self.__db)
        event_manager = EventManager(self.__db)
        nomination_manager = NominationManager(self.__db)

        decoded_token = await token_manager.decode_token(token, response)
        event_db = await event_manager.get_by_id_or_raise_if_not_found(event_id)
        await event_manager.raise_exception_if_user_not_judge_or_owner(event_db, decoded_token.user_id)
        nomination_db = await nomination_manager.get_by_id_or_raise_exception_if_not_found(nomination_id)

        return await self.__system_notice_manager.send_certificates(
            event_db, nomination_db, background_tasks
        )

    async def send_general_mail(self, message_text: str, background_tasks: BackgroundTasks):
        await self.__system_notice_manager.send_general_message(message_text, background_tasks)
        return {"message": self.__confirmation_message}
    
    async def send_nomination_event_registration_mail(self, participant_id: int, event_id: int, nomination_id: int):
        nomination_manager = NominationManager(self.__db)
        event_manager = EventManager(self.__db)
        participant_manager = ParticipantManager(self.__db)
        participant = await participant_manager.get_by_id_or_raise_if_not_found(participant_id)
        nomination = await nomination_manager.get_by_id_or_raise_exception_if_not_found(nomination_id)
        event = await event_manager.get_by_id_or_raise_if_not_found(event_id)

        return await self.__system_notice_manager.send_nomination_event_registration_notice(participant.email, event.name, nomination.name)