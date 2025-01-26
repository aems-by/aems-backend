from urls import URLs
from fastapi import APIRouter
from config import get_settings
from managers.feedback_manager import FeedbackManager
from managers.mail_manager import MailManager
from fastapi import UploadFile
from managers.file_manager import FileManager
from db.schemas.file_params.file_extensions import FileExtensions
from db.schemas.file_params.file_size_limits import FileSizeLimitBytes

settings = get_settings()
feedback = APIRouter(prefix=URLs.feedback_prefix.value, tags=URLs.feedback_tag.value)


@feedback.post(URLs.send_feedback.value)
async def send_user_feedback(
    name: str, surname: str, user_email: str, message: str, file: UploadFile = None
) -> None:
    if file:
        await __check_file(file)

    feedback_manager = FeedbackManager()
    body = feedback_manager.form_user_feedback(name, surname, user_email, message)
    mail_manager = MailManager()
    await mail_manager.send_mail(
        settings.mail_user_sender,
        settings.mail_user_sender["login"],
        feedback_manager.subject,
        body,
        file,
    )

    return {"message": "feedback sent"}


async def __check_file(file: UploadFile):
    file_manger = FileManager()
    await file_manger.get_file_info(file)
    file_manger.validate_file_extension(
        file.filename, [ext for category in FileExtensions for ext in category.value]
    )
    file_manger.validate_file_size(FileSizeLimitBytes.MAIL_limit.value)
