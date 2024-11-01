from starlette.responses import Response
from sqlalchemy.orm import Session
from managers.system_notice_manager import SystemNoticeManager


class SystemNoticeService:

    def __init__(self, db: Session = None):
        self.__db = db
        self.__system_notice_manager = SystemNoticeManager(db)

        self.__confirmation_message = "confirmation message sent"

    async def send_user_registration_notice(self, password: str, user_email: str):
        await self.__system_notice_manager.send_user_registration_notice(password, user_email)
        return {"message": self.__confirmation_message}

    async def send_participant_registration_notice(self, participant_email: str, user_full_name: str):
        await self.__system_notice_manager.send_participant_registration_notice(participant_email, user_full_name)
        return {"message": self.__confirmation_message}

    async def regenerate_token(self, token: str, response: Response):
        await self.__system_notice_manager.regenerate_token(token, response)
        return {"message": self.__confirmation_message}

    async def send_judge_added_notice(
        self, judges_ids: list[int], user_full_name: str, event_name: str, event_id: int
    ):
        await self.__system_notice_manager.send_judge_added_notice(
            judges_ids, user_full_name, event_name, event_id
        )
        return {"message": self.__confirmation_message}

    async def send_user_password_changed_notice(self, user_email: str):
        await self.__system_notice_manager.send_user_password_changed_notice(user_email)
        return {"message": self.__confirmation_message}
