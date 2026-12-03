import datetime
from multiprocessing import Event
from db.models.certifiacte import Certificate
from db.models.nomination import Nomination
from db.models.participant import Participant
from db.schemas.certificate.get_certificate_info import GetCertificateInfoSchema
from fastapi import HTTPException, BackgroundTasks
from managers.certificate_manager import CertificateManager
from managers.file_manager import FileManager
from managers.participant import ParticipantManager
from managers.reset_token_manager import ResetTokenManager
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
        self.__certificates_sent = "started certificate sending proccess"

    async def send_user_registration_notice(self, user_email: str):
        user_manager = UserManager(self.__db)

        user_manager.get_user_by_email_or_raise_if_not_found(user_email)
        token = self.__generate_token(user_email)

        await self.__send_token(user_email, token)

    async def send_verification_code(self, user_email: str, code: str):
        """Отправляет одноразовый код подтверждения почты новому пользователю."""
        feedback_manager = FeedbackManager()
        body = feedback_manager.form_email_verification_code(user_email, code)

        try:
            await self.__send_mail(user_email, feedback_manager.subject, body)
        except Exception as e:
            # письмо ушло в фоне: ошибку SMTP гасим, пользователь может
            # запросить повторную отправку кода на странице подтверждения
            print(f"Error sending verification code to {user_email}: {e}")

    async def send_participant_transfer_code(
        self, sender_email: str, participant_name: str, recipient_email: str, code: str
    ):
        """Письмо с одноразовым кодом передачи участника (отправителю)."""
        feedback_manager = FeedbackManager()
        body = feedback_manager.form_participant_transfer_code(
            participant_name, recipient_email, code
        )

        try:
            await self.__send_mail(sender_email, feedback_manager.subject, body)
        except Exception as e:
            # письмо уходит в фоне: ошибку SMTP гасим, отправитель может
            # запросить повторную отправку кода
            print(f"Error sending transfer code to {sender_email}: {e}")

    async def send_participant_transfer_notice(
        self, recipient_email: str, participant_name: str, sender_email: str
    ):
        """Уведомление получателя о том, что участник передан ему."""
        feedback_manager = FeedbackManager()
        body = feedback_manager.form_participant_transfer_notice(
            participant_name, sender_email
        )

        try:
            await self.__send_mail(recipient_email, feedback_manager.subject, body)
        except Exception as e:
            print(f"Error sending transfer notice to {recipient_email}: {e}")

    async def send_user_approval_notice(self, user_email: str):
        """Уведомление: администратор подтвердил данные пользователя."""
        feedback_manager = FeedbackManager()
        body = feedback_manager.form_user_approval_notice(user_email)

        try:
            await self.__send_mail(user_email, feedback_manager.subject, body)
        except Exception as e:
            print(f"Error sending approval notice to {user_email}: {e}")

    async def regenerate_token(self, token: str, response: Response):
        token_manager = ResetTokenManager(self.__db)
        user_manager = UserManager(self.__db)

        user_id = token_manager.decode_expired_token(token)
        user = user_manager.get_user_by_id_or_raise_if_not_found(user_id)
        new_token = self.__generate_token(user.email)

        await self.__send_token(user.email, new_token)

    async def send_participant_registration_notice(
        self, participant_email: str, user_full_name: str, token: str
    ):
        feedback_manager = FeedbackManager()
        body = feedback_manager.form_participant_registration_notice(
            participant_email, user_full_name, token
        )

        await self.__send_mail(participant_email, feedback_manager.subject, body)

    async def send_judge_added_notice(
        self, judges_ids: list[int], user_full_name: str, event_name: str, event_id: int, nomination_name: str
    ):
        user_manager = UserManager(self.__db)
        judges = user_manager.get_judges_by_ids(judges_ids)

        if not judges:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail={"error": self.__judges_not_found},
            )

        judges_emails = []
        for judge in judges:
            judges_emails.append(judge.email)

        feedback_manager = FeedbackManager()
        body = {}

        for judge in judges_emails:
            body.update({
                judge: (
                    feedback_manager.form_judge_added_notice(
                        judge, user_full_name, event_name, event_id, nomination_name
                    )
                )
            })

        mail_manager = MailManager()
        await mail_manager.send_bulk_mail(
            settings.mail_system_sender, judges_emails, feedback_manager.subject, body
        )

    async def send_user_password_changed_notice(self, user_email):
        feedback_manager = FeedbackManager()
        body = feedback_manager.form_password_changed_notice(user_email)

        mail_manager = MailManager()
        await mail_manager.send_mail(
            settings.mail_system_sender, user_email, feedback_manager.subject, body
        )

    async def send_reset_password_link(self, user_email: str, token: str):
        feedback_manager = FeedbackManager()
        body = feedback_manager.form_reset_password_notice(token)

        mail_manager = MailManager()
        await mail_manager.send_mail(
            settings.mail_system_sender, user_email, feedback_manager.subject, body
        )
    
    async def send_general_message(self,  message_text: str, background_tasks: BackgroundTasks):
        feedback_manager = FeedbackManager()
        mail_manager = MailManager()
        user_manager = UserManager(self.__db)

        body = feedback_manager.form_general_message(message_text)

        receivers = user_manager.get_user_emails()

        await mail_manager.send_general_msg(
            settings.mail_system_sender, receivers, feedback_manager.subject, body, background_tasks
        )
        
    async def send_certificates(self, event_db: type(Event), nomination_db: type(Nomination), background_tasks: BackgroundTasks):
        certificate_manager = CertificateManager(self.__db)
        participant_manager = ParticipantManager(self.__db)
        file_manager = FileManager()

        certificates_info = certificate_manager.get_all_certificates_from_event_nomination(event_db.name, nomination_db.name)
        usedEmails = set()
        for certificate in certificates_info:
            participant_db = participant_manager.get_by_id_or_raise_if_not_found(certificate.participant_id)
            if not participant_db.is_verified or (participant_db.email in usedEmails):
                continue

            file_path = f"certificate_{datetime.datetime.now().strftime('%Y-%m-%d_%H-%M-%S.%f')}.pdf"
            background_tasks.add_task(self.__process_certificate_pdf, file_path, certificate, participant_db.email)
            file_manager.delete_file(file_path, background_tasks)
            usedEmails.add(participant_db.email)
  
        return {"message": self.__certificates_sent}
    
    async def send_nomination_event_registration_notice(
        self, participant_email: str, event_name: int, nomination_name: int
    ):
        feedback_manager = FeedbackManager()
        body = feedback_manager.form_nomination_event_registration_notice(
            participant_email, event_name, nomination_name
        )

        await self.__send_mail(participant_email, feedback_manager.subject, body)
      
    async def __send_token(self, user_email: str, token: str):
        feedback_manager = FeedbackManager()
        body = feedback_manager.form_user_registration_notice(user_email, token)

        guide_file = LocalFile(settings.path_to_guide)
        await guide_file.open()

        await self.__send_mail(user_email, feedback_manager.subject, body, guide_file)

    async def __send_mail(
        self, user_email: str, subject: str, body: str, file: LocalFile | bytes = None
    ):
        mail_manager = MailManager()
        await mail_manager.send_mail(
            settings.mail_system_sender, user_email, subject, body, file
        )

    def __generate_token(self, user_email: str) -> str:
        token_manager = ResetTokenManager(self.__db)
        return token_manager.create_reset_token(user_email)

    async def __process_certificate_pdf(self, file_path: str, certificate: GetCertificateInfoSchema, participant_email: str):
        feedback_manager = FeedbackManager()
        feedback_manager.create_certificate_pdf(file_path, certificate)

        certificate = LocalFile(file_path)
        await certificate.open()

        await self.__send_mail(
            participant_email, feedback_manager.subject, "", certificate
        )
