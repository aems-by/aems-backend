import smtplib
from email.mime.base import MIMEBase
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from config import get_settings
from fastapi import UploadFile
from email import encoders

settings = get_settings()


async def send_mail(
    sender: dict, receiver: str, subject: str, body: str, file: UploadFile
):
    msg = MIMEMultipart()
    msg["From"] = sender["login"]
    msg["To"] = receiver
    msg["Subject"] = subject
    msg.attach(MIMEText(body, "html", "utf-8"))

    if file:
        await __attach_file(file, msg)

    with smtplib.SMTP_SSL(settings.mail_host, settings.mail_port) as server:
        server.login(sender["login"], sender["password"])
        server.sendmail(msg["From"], msg["To"], msg.as_string())


async def __attach_file(file: UploadFile, msg: MIMEMultipart):
    file.file.seek(0)
    file_bytes = await file.read()
    mime_type = file.content_type
    main_type, sub_type = mime_type.split("/", 1)

    part = MIMEBase(main_type, sub_type)
    part.set_payload(file_bytes)
    encoders.encode_base64(part)
    # имя файла подставляется в заголовок: убираем управляющие символы
    # (CRLF — подделка заголовков) и кавычки (разрыв filename="...")
    safe_filename = "".join(
        c for c in (file.filename or "") if c.isprintable() and c not in '"\\'
    ) or "attachment"
    part.add_header("Content-Disposition", f'attachment; filename="{safe_filename}"')

    msg.attach(part)
