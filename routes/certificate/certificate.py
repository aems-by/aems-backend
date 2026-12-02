from typing import Annotated

from fastapi import APIRouter, Depends, Query, BackgroundTasks
from sqlalchemy.orm import Session
from starlette.responses import Response

from dependencies.dependencies import get_db, authorized_only

from routes.certificate.certificate_service import CertificateService
from db.schemas.nomination_event.nomination_event import NominationEventSchema
from managers.nomination_event import NominationEventManager
from urls import URLs
from utils.rate_limit import make_rate_limit
from utils.retriever_util import Retriever
from utils.ip_access import has_foreign_access

certificate = APIRouter(prefix=URLs.certificate_prefix.value, tags=URLs.certificate_tags.value)

# публичная проверка диплома: чтение по id/почте — не чаще 30 запросов
# в минуту с одного IP (защита от перебора последовательных id и PII)
certificate_read_rate_limit = Depends(
    make_rate_limit("certificate_read", limit=30, window_seconds=60)
)


@certificate.get(URLs.get_all_participants_certificates.value)
async def get_all_participants_certificates(
    participant_email: Annotated[str, Query()],
    db: Session = Depends(get_db),
    _rate_limit=certificate_read_rate_limit,
):
    service = CertificateService(db)
    return service.get_all_participants_certificates(
        participant_email
    )


@certificate.get(URLs.get_event_participant_certifiactes.value)
async def get_event_participant_certifiactes(
    participant_email: Annotated[str, Query()],
    event_name: Annotated[str, Query()],
    nomination_name: Annotated[str, Query()] | None = None,
    db: Session = Depends(get_db),
    _rate_limit=certificate_read_rate_limit,
):
    service = CertificateService(db)
    return service.get_event_participant_certifiactes(
        participant_email, event_name, nomination_name
    )


@certificate.get(URLs.get_certificate_by_id.value)
async def get_certificate_by_id(
    certificate_id: Annotated[int, Query()],
    db: Session = Depends(get_db),
    _rate_limit=certificate_read_rate_limit,
):
    service = CertificateService(db)
    return service.get_certificate_by_id(certificate_id)


@certificate.get(URLs.get_certificate_in_pdf.value)
async def get_certificate_in_pdf(
    participant_email: Annotated[str, Query()],
    event_name: Annotated[str, Query()],
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db),
    _rate_limit=certificate_read_rate_limit,
):
    service = CertificateService(db)
    return service.get_certificate_in_pdf(
        participant_email, event_name, background_tasks
    )


@certificate.get(URLs.get_certificate_pdf_by_id.value)
async def get_certificate_pdf_by_id(
    certificate_id: Annotated[int, Query()],
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db),
    _rate_limit=certificate_read_rate_limit,
):
    """Скачать PDF одного диплома по номеру (публичная страница проверки)."""
    service = CertificateService(db)
    return service.get_certificate_pdf_by_id(certificate_id, background_tasks)


@certificate.post(URLs.create_certificate.value)
async def create_certificate(
    response: Response,
    nomination_event: NominationEventSchema,
    participant_id: Annotated[int, Query()],
    token: str = Depends(authorized_only),
    db: Session = Depends(get_db),
):
    # создание диплома — только владелец мероприятия или судья этой номинации
    retriever = Retriever(db)
    (
        decoded_token,
        user_db,
        event_db,
        nomination_db,
        nomination_event_db,
    ) = retriever.get_decoded_token_user_nomination_event_nomination_event(
        response, token, nomination_event
    )
    NominationEventManager(db).raise_exception_if_user_not_owner_or_judge(
        decoded_token.user_id,
        nomination_event_db,
        event_db,
        has_foreign_access(None, decoded_token.role),
    )

    service = CertificateService(db)
    return service.create_certificate(
        nomination_event, participant_id
    )


@certificate.post(URLs.create_certificate_for_each_participant.value)
async def create_certificate_for_each_participant(
    response: Response,
    nomination_event: NominationEventSchema,
    background_tasks: BackgroundTasks,
    token: str = Depends(authorized_only),
    db: Session = Depends(get_db),
):
    # массовая рассылка дипломов — только владелец или судья номинации
    retriever = Retriever(db)
    (
        decoded_token,
        user_db,
        event_db,
        nomination_db,
        nomination_event_db,
    ) = retriever.get_decoded_token_user_nomination_event_nomination_event(
        response, token, nomination_event
    )
    NominationEventManager(db).raise_exception_if_user_not_owner_or_judge(
        decoded_token.user_id,
        nomination_event_db,
        event_db,
        has_foreign_access(None, decoded_token.role),
    )

    service = CertificateService(db)
    return await service.create_certificate_for_each_participant(nomination_event, background_tasks)
