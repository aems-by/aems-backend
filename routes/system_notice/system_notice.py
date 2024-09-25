from config import get_settings
from managers.mail_manager import MailManager
from managers.feedback_manager import FeedbackManager
from managers.user import UserManager
from managers.token import TokenManager
from dependencies.dependencies import get_db
from sqlalchemy.orm import Session
from urls import URLs
from fastapi import APIRouter, Depends, Response, File
from managers.cypher_manager import CypherManager
from utils.local_file import LocalFile

settings = get_settings()
system_notice = APIRouter(prefix=URLs.system_notice_prefix.value, tags=URLs.system_notice_tag.value)


@system_notice.post(URLs.send_registration_notice.value)
async def send_registration_notice(password: str, user_email: str, db: Session = Depends(get_db)):
    user_manager = UserManager(db)
    user = user_manager.get_user_by_email_or_raise_if_not_found(user_email)
    token = __generate_token(user.id, user.role, db)

    await __send_token(user_email, token, password)
    return {"message": "confirmation message sent"}


@system_notice.post(URLs.resend_registration_notice.value)
async def regenerate_token(token: str, response: Response, db: Session = Depends(get_db)):
    token_manager = TokenManager(db)
    user_manager = UserManager(db)
    decoded_token = token_manager.decode_token(token, response)
    user = user_manager.get_user_by_id_or_raise_if_not_found(decoded_token.user_id)
    new_token = __generate_token(user.id, user.role, db)

    await __send_token(user.email, new_token, CypherManager().decrypt_password(user.hashed_password))
    return {"message": "confirmation message was resent"}


def __generate_token(user_id: int, role: str, db: Session) -> str:
    token_manager = TokenManager(db)
    return token_manager.generate_token(user_id, role)


async def __send_token(user_email: str, token: str, password: str):
    feedback_manager = FeedbackManager()
    body = feedback_manager.form_registration_notice(user_email, token, user_email, password)

    guide_file = LocalFile(settings.path_to_guide)
    await guide_file.open()

    mail_manager = MailManager()
    await mail_manager.send_mail(
        settings.mail_system_sender, user_email, feedback_manager.subject, body, guide_file
    )
