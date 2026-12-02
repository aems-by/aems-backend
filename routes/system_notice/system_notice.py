from typing import Annotated
from managers.system_notice_manager import SystemNoticeManager
from dependencies.dependencies import authorized_only, get_db
from sqlalchemy.orm import Session
from routes.system_notice.system_notice_service import SystemNoticeService
from managers.participant import ParticipantManager
from urls import URLs
from fastapi import APIRouter, Depends, Response, Query, BackgroundTasks
from utils.rate_limit import make_rate_limit

system_notice = APIRouter(
    prefix=URLs.system_notice_prefix.value, tags=URLs.system_notice_tag.value
)

# защита от email-бомбинга: reset-ссылка — публичный endpoint
reset_link_rate_limit = Depends(
    make_rate_limit("reset_password", limit=5, window_seconds=600)
)


@system_notice.post(URLs.send_user_registration_notice.value)
async def send_user_registration_notice(
    response: Response,
    user_email: str,
    token: str = Depends(authorized_only),
    db: Session = Depends(get_db),
):
    service = SystemNoticeService(db)
    return await service.send_user_registration_notice(response, token, user_email)


# Публичный endpoint: первичная активация по токену из письма (FirstAuth).
@system_notice.post(URLs.resend_registration_notice.value)
async def regenerate_token(
    token: str, response: Response, db: Session = Depends(get_db)
):
    service = SystemNoticeService(db)
    return await service.regenerate_token(token, response)


@system_notice.post(URLs.send_participant_registration_notice.value)
async def send_participant_registration_notice(
    response: Response,
    participant_email: str,
    user_full_name: str,
    token: str = Depends(authorized_only),
    db: Session = Depends(get_db),
):
    service = SystemNoticeService(db)
    return await service.send_participant_registration_notice(
        response, token, participant_email, user_full_name
    )


@system_notice.post(URLs.send_judge_added_notice.value)
async def send_judge_added_notice(
    response: Response,
    judges_ids: list[int],
    user_full_name: str,
    event_name: str,
    event_id: int,
    nomination_name: str,
    token: str = Depends(authorized_only),
    db: Session = Depends(get_db),
):
    service = SystemNoticeService(db)
    return await service.send_judge_added_notice(
        response,
        token,
        judges_ids,
        user_full_name,
        event_name,
        event_id,
        nomination_name,
    )


@system_notice.post(URLs.send_password_changed_notice.value)
async def send_user_password_changed_notice(
    response: Response,
    user_email: str,
    token: str = Depends(authorized_only),
    db: Session = Depends(get_db),
):
    service = SystemNoticeService(db)
    return await service.send_user_password_changed_notice(
        response, token, user_email
    )


# Публичный endpoint: восстановление пароля ("забыли пароль").
# Оставлен без auth, т.к. вызывается неаутентифицированным пользователем;
# токен валидируется и одноразов. Rate limit — от email-бомбинга.
@system_notice.post(URLs.send_reset_password_link.value)
async def send_reset_password_link(
    user_email: str,
    _rate_limit=reset_link_rate_limit,
    db: Session = Depends(get_db),
):
    service = SystemNoticeService(db)
    return await service.send_reset_password_link(user_email)


@system_notice.get(URLs.send_verification_link.value)
async def send_verification_link(
    response: Response,
    background_tasks: BackgroundTasks,
    token: str = Depends(authorized_only),
    db: Session = Depends(get_db),
):
    service = SystemNoticeService(db)
    await service.send_verification_notice(response, token, background_tasks)


@system_notice.post(URLs.send_certificates.value)
async def send_certificates(
    response: Response,
    background_tasks: BackgroundTasks,
    event_id: Annotated[int, Query()],
    nomination_id: Annotated[int, Query()],
    token: str = Depends(authorized_only),
    db: Session = Depends(get_db),
):
    service = SystemNoticeService(db)
    return await service.send_certificates(
        token, response, event_id, nomination_id, background_tasks
    )

@system_notice.post(URLs.send_general_mail.value)
async def send_general_mail(
    response: Response,
    message_text: str,
    backgound_tasks: BackgroundTasks,
    token: str = Depends(authorized_only),
    db: Session = Depends(get_db),
):
    service = SystemNoticeService(db)
    return await service.send_general_mail(
        response, token, message_text, backgound_tasks
    )

@system_notice.post(URLs.send_nomination_event_registation.value)
async def send_nomination_event_registation(
    response: Response,
    participant_id: int,
    event_id: int,
    nomination_id: int,
    token: str = Depends(authorized_only),
    db: Session = Depends(get_db),
):
    service = SystemNoticeService(db)
    return await service.send_nomination_event_registration_mail(
        response, token, participant_id, event_id, nomination_id
    )
