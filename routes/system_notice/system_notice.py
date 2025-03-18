from typing import Annotated
from managers.system_notice_manager import SystemNoticeManager
from dependencies.dependencies import authorized_only, get_db
from sqlalchemy.orm import Session
import asyncio
from dependencies.dependencies import get_db
from sqlalchemy.ext.asyncio import AsyncSession
from routes.system_notice.system_notice_service import SystemNoticeService
from urls import URLs
from fastapi import APIRouter, Depends, Response, Query, BackgroundTasks

system_notice = APIRouter(
    prefix=URLs.system_notice_prefix.value, tags=URLs.system_notice_tag.value
)


@system_notice.post(URLs.send_user_registration_notice.value)
async def send_user_registration_notice(user_email: str, db: AsyncSession = Depends(get_db)):
    service = SystemNoticeService(db)
    return await service.send_user_registration_notice(user_email)


@system_notice.post(URLs.resend_registration_notice.value)
async def regenerate_token(
    token: str, response: Response, db: AsyncSession = Depends(get_db)
):
    service = SystemNoticeService(db)
    return await service.regenerate_token(token, response)


@system_notice.post(URLs.send_participant_registration_notice.value)
async def send_participant_registration_notice(
    participant_email: str, user_full_name: str, db: AsyncSession = Depends(get_db)
):
    service = SystemNoticeService(db)
    return await service.send_participant_registration_notice(
        participant_email, user_full_name
    )


@system_notice.post(URLs.send_judge_added_notice.value)
async def send_judge_added_notice(
    judges_ids: list[int], 
    user_full_name: str, 
    event_name: str, 
    event_id: int, 
    nomination_name: str, 
    db: AsyncSession = Depends(get_db)
):
    service = SystemNoticeService(db)
    return await service.send_judge_added_notice(
        judges_ids, user_full_name, event_name, event_id, nomination_name
    )


@system_notice.post(URLs.send_password_changed_notice.value)
async def send_user_password_changed_notice(user_email: str):
    service = SystemNoticeService()
    return await service.send_user_password_changed_notice(user_email)


@system_notice.post(URLs.send_reset_password_link.value)
async def send_reset_password_link(user_email: str, db: AsyncSession = Depends(get_db)):
    service = SystemNoticeService(db)
    return await service.send_reset_password_link(user_email)

@system_notice.get(URLs.send_verification_link.value)
async def send_verification_link(background_tasks: BackgroundTasks, db: AsyncSession = Depends(get_db)):
    service = SystemNoticeService(db)
    await service.send_verification_notice(background_tasks)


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
async def send_general_mail(message_text: str, backgound_tasks: BackgroundTasks, db: AsyncSession = Depends(get_db)):
    service = SystemNoticeService(db)
    return await service.send_general_mail(message_text, backgound_tasks)

@system_notice.post(URLs.send_nomination_event_registation.value)
async def send_nomination_event_registation(participant_id: int, event_id: int, nomination_id: int, db: AsyncSession = Depends(get_db)):
    service = SystemNoticeService(db)
    return await service.send_nomination_event_registration_mail(participant_id, event_id, nomination_id)  