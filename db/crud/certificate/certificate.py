import datetime
from sqlalchemy.orm import Session

from db.models.certifiacte import Certificate


def get_all_participants_certificates_db(
    db: Session, participant_id: int
):
    certificates_info = (
        db.query(Certificate)
        .filter(Certificate.participant_id == participant_id)
        .all()
    )
    return certificates_info


def get_event_participant_certifiactes_db(
    db: Session, participant_id: int, event_name: str
):
    return (
        db.query(Certificate)
        .filter(
            Certificate.participant_id == participant_id,
            Certificate.event_name.ilike(event_name)
        )
        .all()
    )


def get_event_nomination_participant_db(
    db: Session, participant_id: int, event_name: str, nomination_name: str
):
    return (
        db.query(Certificate)
        .filter(
            Certificate.participant_id == participant_id,
            Certificate.event_name.ilike(event_name),
            Certificate.nomination_name.ilike(nomination_name)
        )
        .first()
    )


def get_certificate_by_id_db(
    db: Session, certificate_id: int
):
    return (
        db.query(Certificate)
        .filter(Certificate.id == certificate_id)
        .first()
    )


def create_certifiicate_db(
    db: Session, event_name: str, nomination_name: str, event_start_date: datetime, educational_institution: str
):
    pass
