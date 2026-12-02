import smtplib
from email.mime.base import MIMEBase
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart

from starlette import status

from config import get_settings
from fastapi import UploadFile, HTTPException, BackgroundTasks
from email import encoders
import asyncio
from concurrent.futures import ThreadPoolExecutor
from email.header import Header

settings = get_settings()


def _safe_attachment_name(filename: str | None) -> str:
    """Имя файла для заголовка Content-Disposition.

    Убирает управляющие символы (CRLF — подделка заголовков письма)
    и кавычки (разрыв filename="..."). Без валидируемого имени —
    возвращаем «attachment».
    """
    cleaned = "".join(
        c for c in (filename or "") if c.isprintable() and c not in '"\\'
    )
    return cleaned or "attachment"


class MailManager:

    def __init__(self):
        self.executor = ThreadPoolExecutor()
        self.__email_doesnt_exist = "email doesn't exist"

    async def send_bulk_mail(
        self,
        sender: dict,
        receivers: list[str],
        subject: str,
        body: dict[str, str],
        file: UploadFile = None,
    ):
        tasks = []
        for receiver in receivers:
            tasks.append(
                self.send_mail_with_error_handling(sender, receiver, subject, body[receiver], file)
            )
        await asyncio.gather(*tasks)

        
    async def send_general_msg(
            self,
            sender: dict,
            receivers: list,
            subject: str,
            body: str,
            background_tasks: BackgroundTasks
    ):
        for receiver in receivers:
            background_tasks.add_task(self.send_mail_with_error_handling, sender, receiver, subject, body)

    async def send_mail_with_error_handling(self, sender, receiver, subject, body, file=None):
        try:
            await self.send_mail(sender, receiver, subject, body, file)
        except Exception as e:
            print(f"Error sending email to {receiver}: {str(e)}")
            return


    async def send_mail(
        self,
        sender: dict,
        receiver: str,
        subject: str,
        body: str,
        file: UploadFile = None,
    ):
        msg = MIMEMultipart()
        msg["From"] = sender["login"]
        msg["To"] = receiver
        msg["Subject"] = subject
        msg.attach(MIMEText(body, "html", "utf-8"))

        if file:
            await self.__attach_file(file, msg)

        loop = asyncio.get_running_loop()
        await loop.run_in_executor(self.executor, self.__send_email, msg, sender)

    def __send_email(self, msg, sender):
        try:
            with smtplib.SMTP_SSL(settings.mail_host, settings.mail_port) as server:
                server.login(sender["login"], sender["password"])
                server.sendmail(msg["From"], msg["To"], msg.as_string())

        except smtplib.SMTPException:
            self.__raise_exception_if_email_not_sent()

    async def __attach_file(self, file: UploadFile, msg: MIMEMultipart):
        file.file.seek(0)
        file_bytes = await file.read()
        mime_type = file.content_type
        main_type, sub_type = mime_type.split("/", 1)

        part = MIMEBase(main_type, sub_type)
        part.set_payload(file_bytes)
        encoders.encode_base64(part)
        # имя файла попадает в заголовок: убираем управляющие символы
        # (CRLF — подделка заголовков) и кавычки (разрыв filename="...")
        safe_filename = _safe_attachment_name(file.filename)
        encoded_filename = Header(safe_filename, "utf-8").encode()
        part.add_header(
            "Content-Disposition", f'attachment; filename="{encoded_filename}"'
        )

        msg.attach(part)
        await file.close()

    def __raise_exception_if_email_not_sent(self):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail={"error": self.__email_doesnt_exist}
        )
