from typing import Annotated

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session
from dependencies.dependencies import get_db, authorized_only

from routes.certificate.certificate_service import CertificateService
from db.schemas.nomination_event.nomination_event import NominationEventSchema
from urls import URLs

certificate = APIRouter(prefix=URLs.certificate_prefix.value, tags=URLs.certificate_tags.value)


@certificate.get(URLs.get_all_participants_certificates.value)
async def get_all_participants_certificates(
    participant_email: Annotated[str, Query()],
    db: Session = Depends(get_db)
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
    db: Session = Depends(get_db)
):
    service = CertificateService(db)
    return service.get_event_participant_certifiactes(
        participant_email, event_name, nomination_name
    )


@certificate.post(URLs.create_certificate.value)
async def create_certificate(
    nomination_event: NominationEventSchema,
    participant_id: Annotated[int, Query()],
    db: Session = Depends(get_db)
):
    service = CertificateService(db)
    return service.create_certificate(
        nomination_event, participant_id
    )