from fastapi import HTTPException
from starlette import status
from starlette.responses import Response

from config import get_settings
from sqlalchemy.orm import Session

from managers.cypher_manager import CypherManager
from managers.feedback_manager import FeedbackManager
from managers.mail_manager import MailManager
from managers.token import TokenManager
from managers.user import UserManager
from utils.local_file import LocalFile

settings = get_settings()


class SystemNoticeManager:

    def __init__(self, db: Session):
        self.__db = db

        self.__judges_not_found = "judges not found"

    async def send_user_registration_notice(self, password: str, user_email: str):
        user_manager = UserManager(self.__db)
        user = user_manager.get_user_by_email_or_raise_if_not_found(user_email)
        token = self.__generate_token(user.id, user.role, self.__db)

        await self.__send_token(user_email, token, password)

    async def regenerate_token(self, token: str, response: Response, db: Session):
        token_manager = TokenManager(db)
        user_manager = UserManager(db)
        decoded_token = token_manager.decode_token(token, response)
        user = user_manager.get_user_by_id_or_raise_if_not_found(decoded_token.user_id)
        new_token = self.__generate_token(user.id, user.role, db)

        await self.__send_token(user.email, new_token, CypherManager().decrypt_password(user.hashed_password))

    async def send_participant_registration_notice(self, participant_email: str, user_full_name: str):
        feedback_manager = FeedbackManager()
        body = feedback_manager.form_participant_registration_notice(participant_email, user_full_name)

        await self.__send_mail(participant_email, feedback_manager.subject, body)

    async def send_judge_added_notice(
        self, judges_ids: list[int], user_full_name: str, event_name: str, event_id: int
    ):
        user_manager = UserManager(self.__db)
        judges = user_manager.get_judges_by_ids(judges_ids)

        if not judges:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail={"error": self.__judges_not_found}
            )

        judges_emails = []
        for judge in judges:
            judges_emails.append(judge.email)

        feedback_manager = FeedbackManager()
        body = {}

        for judge in judges_emails:
            body.update({
                judge: (feedback_manager.form_judge_added_notice(judge, user_full_name, event_name, event_id))
            })

        mail_manager = MailManager()
        await mail_manager.send_bulk_mail(settings.mail_system_sender, judges_emails, feedback_manager.subject, body)

    async def send_user_password_changed_notice(self, user_email):
        feedback_manager = FeedbackManager()
        body = feedback_manager.form_password_changed_notice(user_email)

        mail_manager = MailManager()
        await mail_manager.send_mail(settings.mail_system_sender, user_email, feedback_manager.subject, body)

    async def send_reset_password_link(self, user_email: str, token: str):
        feedback_manager = FeedbackManager()
        body = feedback_manager.form_reset_password_notice(token)

        mail_manager = MailManager()
        await mail_manager.send_mail(settings.mail_system_sender, user_email, feedback_manager.subject, body)

    async def __send_token(self, user_email: str, token: str, password: str):
        feedback_manager = FeedbackManager()
        body = feedback_manager.form_user_registration_notice(user_email, token, user_email, password)

        guide_file = LocalFile(settings.path_to_guide)
        await guide_file.open()

        await self.__send_mail(user_email, feedback_manager.subject, body, guide_file)

    async def __send_mail(self, user_email: str, subject: str, body: str, file: LocalFile = None):
        mail_manager = MailManager()
        await mail_manager.send_mail(
            settings.mail_system_sender, user_email, subject, body, file
        )

    async def __generate_token(self, user_id: int, role: str, db: Session) -> str:
        token_manager = TokenManager(db)
        return token_manager.generate_token(user_id, role)

